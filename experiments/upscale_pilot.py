"""UP-001: a two-second, single-GPU comparison; explicit local inputs only."""
import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(8 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def tiled(image, scale, infer, core=256, context=32, deadline=float('inf')):
    """Stitch source-pixel cores, discarding each tile's scaled context."""
    import numpy as np
    height, width, channels = image.shape
    if scale not in (2, 4) or core <= 0 or context < 0:
        raise ValueError('Invalid tiling settings.')
    if max(height * scale, width * scale) > 4096:
        raise ValueError('Native output exceeds the pilot pixel limit.')
    result = np.empty((height * scale, width * scale, channels), dtype=np.uint8)
    for y in range(0, height, core):
        for x in range(0, width, core):
            if time.monotonic() >= deadline:
                raise TimeoutError('Aggregate inference deadline exceeded.')
            bottom, right = min(y + core, height), min(x + core, width)
            top, left = max(0, y - context), max(0, x - context)
            stop_y, stop_x = min(height, bottom + context), min(width, right + context)
            tile = infer(image[top:stop_y, left:stop_x])
            if tile.shape != ((stop_y - top) * scale, (stop_x - left) * scale, channels):
                raise ValueError('Model output does not match native-scale coordinates.')
            offset_y, offset_x = (y - top) * scale, (x - left) * scale
            result[y*scale:bottom*scale, x*scale:right*scale] = tile[
                offset_y:offset_y+(bottom-y)*scale, offset_x:offset_x+(right-x)*scale]
    return result


def probe(path, frames=False):
    command = ['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json']
    if frames:
        command += ['-count_frames']
    return json.loads(subprocess.check_output([*command, str(path)], text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--weights', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--start', type=float, default=1800)
    parser.add_argument('--device', choices=['cuda:0'], required=True)
    args = parser.parse_args()
    required_tmp = (Path.home() / 'home.codex/tmp').resolve()
    scratch = args.scratch.resolve()
    root = Path(os.environ['FUTBOL_DATA_DIR']).resolve()
    if required_tmp not in scratch.parents or not scratch.is_dir():
        parser.error('Scratch must be an existing task folder under ~/home.codex/tmp.')
    if any(Path(os.environ.get(key, '')).resolve() != required_tmp for key in ('TMPDIR', 'TMP', 'TEMP')):
        parser.error('TMPDIR, TMP and TEMP must use ~/home.codex/tmp.')
    if root not in args.output.resolve().parents or args.start < 0:
        parser.error('Output must be inside the configured data root; start must be nonnegative.')
    lock = (required_tmp / 'futbol-gpu-0.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    args.output.mkdir(parents=True, exist_ok=False)
    report = {'spec': 'UP-001', 'status': 'incomplete', 'command': sys.argv,
              'source': str(args.source.resolve()), 'source_sha256': digest(args.source),
              'source_interval': [args.start, args.start + 2], 'geometry': 'unchanged source fisheye',
              'normalization': 'fps=25, lossless FFV1 intermediate; identical input for all variants',
              'color_policy': 'Source metadata recorded; common limited BT.709 assumption if unspecified; explicit full RGB to limited BT.709 export',
              'general_denoise_strength': 1.0,
              'fps': '25/1', 'core_source_pixels': 256, 'context_source_pixels': 32,
              'device': args.device, 'runs': [], 'errors': []}
    manifest = args.output / 'run.json'
    started = time.monotonic()
    try:
        import cv2
        import numpy as np
        import torch
        from spandrel import ImageModelDescriptor, ModelLoader
        torch.set_num_threads(2)
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable; no CPU fallback.')
        source_info = probe(args.source)
        source_video = next(s for s in source_info['streams'] if s['codec_type'] == 'video')
        report['source_stream'] = source_video
        report['environment'] = {k: importlib.metadata.version(k) for k in
                                 ('torch', 'torchvision', 'spandrel', 'safetensors', 'einops', 'opencv-python')}
        report['gpu'] = torch.cuda.get_device_name(0)
        report['gpu_total_bytes'] = torch.cuda.get_device_properties(0).total_memory
        report['git_revision'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        pts_command = ['ffprobe', '-v', 'error', '-read_intervals', f'{args.start}%+15',
                       '-select_streams', 'v:0', '-show_frames', '-show_entries',
                       'frame=best_effort_timestamp_time', '-of', 'json', str(args.source)]
        pts = json.loads(subprocess.check_output(pts_command, text=True))['frames']
        report['source_frame_pts'] = [f['best_effort_timestamp_time'] for f in pts
                                     if args.start <= float(f['best_effort_timestamp_time']) < args.start + 2]
        if not report['source_frame_pts']:
            raise RuntimeError('Could not establish the selected source PTS interval.')
        sample = scratch / 'sample.mkv'
        prepare_start = time.monotonic()
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-ss', str(args.start), '-i', str(args.source),
                        '-t', '2', '-map', '0:v:0', '-map', '0:a:0?', '-vf',
                        'fps=25,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                        '-c:v', 'ffv1', '-level', '3', '-threads', '2', '-c:a', 'pcm_s16le', str(sample)], check=True)
        report['preparation_seconds'] = time.monotonic() - prepare_start
        report['normalized_input'] = probe(sample, frames=True)
        sample_stream = next(s for s in report['normalized_input']['streams'] if s['codec_type'] == 'video')
        count = int(sample_stream['nb_read_frames'])
        width, height = sample_stream['width'], sample_stream['height']
        if not 1 <= count <= 60 or max(width*4, height*4) > 4096:
            raise ValueError('Input exceeds the frame or native-output bounds.')
        report['normalized_frame_to_source_time'] = {'first_nominal': args.start, 'step': '1/25',
                                                    'note': 'CFR normalization; original PTS are recorded separately.'}
        report['input_shape'] = [width, height]
        report['output_shape'] = [width*2, height*2]
        report['native_shapes'] = {'general': [width*4, height*4], 'x2plus': [width*2, height*2]}
        audio_input = sample
        if any(s['codec_type'] == 'audio' for s in report['normalized_input']['streams']):
            audio_input = scratch / 'common-audio.m4a'
            subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(sample), '-vn',
                            '-t', str(count/25), '-c:a', 'aac', str(audio_input)], check=True)
        def audio_hash(path):
            return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                            '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash',
                                            '-hash', 'sha256', '-'], text=True).strip()
        common_audio_hash = None
        manifest.write_text(json.dumps(report, indent=2) + '\n')
        deadline = time.monotonic() + 600
        variants = [('lanczos', None, 2), ('general', 'realesr-general-x4v3.pth', 4),
                    ('x2plus', 'RealESRGAN_x2plus.pth', 2)]
        common_hash = None
        for name, filename, scale in variants:
            begin = time.monotonic()
            item = {'name': name, 'status': 'running', 'native_scale': scale, 'frames': 0, 'pipeline_seconds': 0.0,
                    'pipe_write_seconds': 0.0, 'cuda_kernel_seconds': 0.0}
            report['runs'].append(item)
            manifest.write_text(json.dumps(report, indent=2) + '\n')
            model = None
            if filename:
                weight = args.weights / filename
                item.update(weights=str(weight), weights_bytes=weight.stat().st_size, weights_sha256=digest(weight))
                model = ModelLoader().load_from_file(str(weight))
                if not isinstance(model, ImageModelDescriptor) or model.scale != scale:
                    raise ValueError('Unexpected model architecture or native scale.')
                model = model.to(device=args.device).eval()
                item['dtype'] = 'float16' if model.supports_half else 'float32'
                if model.supports_half:
                    model.half()
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
            item['load_seconds'] = time.monotonic() - begin
            temporary = scratch / (name + '.mp4')
            log = (scratch / (name + '-encode.log')).open('w')
            command = ['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                       '-s', f'{width*2}x{height*2}', '-r', '25', '-i', 'pipe:0', '-i', str(audio_input),
                       '-map', '0:v:0', '-map', '1:a:0?', '-c:v', 'libx264', '-preset', 'fast',
                       '-crf', '18', '-threads', '2', '-vf',
                       'scale=in_range=full:out_range=limited:out_color_matrix=bt709',
                       '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709',
                       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy',
                       '-t', str(count/25), '-movflags', '+faststart', str(temporary)]
            encoder = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
            capture = cv2.VideoCapture(str(sample))
            sequence_hash = hashlib.sha256()
            def infer(tile):
                tensor = torch.from_numpy(tile[:, :, ::-1].copy()).permute(2, 0, 1).unsqueeze(0)
                tensor = tensor.to(device=args.device, dtype=torch.float16 if model.supports_half else torch.float32).div_(255)
                first, last = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                first.record()
                with torch.inference_mode():
                    value = model(tensor).clamp(0, 1)
                if not torch.isfinite(value).all():
                    raise FloatingPointError('Non-finite model output; no precision fallback.')
                last.record()
                last.synchronize()
                item['cuda_kernel_seconds'] += first.elapsed_time(last) / 1000
                return value[0].float().cpu().numpy().transpose(1, 2, 0)[:, :, ::-1].__mul__(255).round().astype(np.uint8)
            try:
                while True:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    if item['frames'] >= count or time.monotonic() >= deadline:
                        raise TimeoutError('Frame/deadline bound exceeded.')
                    sequence_hash.update(frame.tobytes())
                    tick = time.monotonic()
                    native = tiled(frame, scale, infer, deadline=deadline) if model else frame
                    result = cv2.resize(native, (width*2, height*2), interpolation=cv2.INTER_LANCZOS4)
                    item['pipeline_seconds'] += time.monotonic() - tick
                    if item['frames'] in (0, count//2, count-1):
                        cv2.imwrite(str(args.output / f'{name}-frame-{item["frames"]:03d}.png'), result)
                    tick = time.monotonic()
                    encoder.stdin.write(result.tobytes())
                    item['pipe_write_seconds'] += time.monotonic() - tick
                    item['frames'] += 1
                    if item['frames'] % 10 == 0:
                        print(f'{name}: {item["frames"]}/{count}', flush=True)
                encoder.stdin.close()
                if encoder.wait(timeout=60):
                    raise RuntimeError('Encoder failed; see task encode log.')
            finally:
                capture.release()
                if encoder.poll() is None:
                    encoder.terminate()
                    encoder.wait(timeout=10)
                log.close()
            item['decoded_input_sha256'] = sequence_hash.hexdigest()
            if common_hash is None:
                common_hash = item['decoded_input_sha256']
            if item['frames'] != count or item['decoded_input_sha256'] != common_hash:
                raise ValueError('Variants did not consume identical frame sequences.')
            if model:
                item['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
                item['cuda_peak_reserved_bytes'] = torch.cuda.max_memory_reserved()
                model.to('cpu')
                del model
                torch.cuda.empty_cache()
            item['elapsed_seconds'] = time.monotonic() - begin
            item['pipeline_seconds_per_frame'] = item['pipeline_seconds'] / count
            item['probe'] = probe(temporary, frames=True)
            streams = item['probe']['streams']
            video = next(s for s in streams if s['codec_type'] == 'video')
            duration = count / 25
            if int(video['nb_read_frames']) != count or (video['width'], video['height']) != (width*2, height*2):
                raise ValueError('Output shape/frame count mismatch.')
            if abs(float(item['probe']['format']['duration']) - duration) > .04 + 1e-6:
                raise ValueError('Output duration mismatch.')
            if any(s['codec_type'] == 'audio' for s in report['normalized_input']['streams']):
                audio = next(s for s in streams if s['codec_type'] == 'audio')
                item['encoded_audio_sha256'] = audio_hash(temporary)
                if common_audio_hash is None:
                    common_audio_hash = item['encoded_audio_sha256']
                if item['encoded_audio_sha256'] != common_audio_hash:
                    raise ValueError('Encoded audio differs between variants.')
            subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(temporary), '-f', 'null', '-'], check=True)
            final = args.output / (name + '.mp4')
            temporary.rename(final)
            item.update(status='complete', output=str(final), output_bytes=final.stat().st_size, decode_exit_code=0)
            manifest.write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps({k: item.get(k) for k in ('name', 'frames', 'pipeline_seconds_per_frame', 'cuda_peak_allocated_bytes')}), flush=True)
        middle = count//2
        crop = [620, 270, min(876, width), min(526, height)]
        panels = []
        for name, _, _ in variants:
            frame = cv2.imread(str(args.output / f'{name}-frame-{middle:03d}.png'))
            x0, y0, x1, y1 = crop
            panel = frame[y0*2:y1*2, x0*2:x1*2]
            panel = cv2.copyMakeBorder(panel, 40, 0, 0, 0, cv2.BORDER_CONSTANT)
            cv2.putText(panel, name, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 1, cv2.LINE_AA)
            panels.append(panel)
        cv2.imwrite(str(args.output / 'comparison.png'), np.concatenate(panels, axis=1))
        report['comparison'] = {'frame_id': middle, 'source_pixel_crop': crop,
                                'image': str(args.output / 'comparison.png')}
        if digest(args.source) != report['source_sha256']:
            raise ValueError('Source changed during the experiment.')
        report['status'] = 'complete'
    except Exception as error:
        report['errors'].append(repr(error))
        if report['runs'] and report['runs'][-1]['status'] == 'running':
            report['runs'][-1]['status'] = 'failed'
        raise
    finally:
        report['elapsed_seconds'] = time.monotonic() - started
        manifest.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
