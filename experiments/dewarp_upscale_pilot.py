"""Two-second, fixed-view fisheye/x2plus comparison; no ball tracking."""
import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import subprocess
import time

from upscale_pilot import digest, probe, tiled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'weights', 'output', 'scratch'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    temporary = (Path.home() / 'home.codex/tmp').resolve()
    root = Path(os.environ['FUTBOL_DATA_DIR']).resolve()
    if any(Path(os.environ.get(k, '')).resolve() != temporary for k in ('TMPDIR', 'TMP', 'TEMP')):
        parser.error('Use the mandated temporary root.')
    if temporary not in args.scratch.resolve().parents or not args.scratch.is_dir():
        parser.error('Use an existing task scratch folder.')
    if root not in args.output.resolve().parents:
        parser.error('Keep outputs in the configured external data root.')
    lock = (temporary / 'futbol-gpu-0.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    args.output.mkdir(exist_ok=False, parents=True)
    weight = args.weights / 'RealESRGAN_x2plus.pth'
    report = {
        'status': 'incomplete', 'spec': 'docs/specs/dewarped-upscaling-comparison.md',
        'source': str(args.source.resolve()), 'source_sha256': digest(args.source),
        'source_interval': [1800, 1802], 'normalization': 'fps=25 lossless FFV1',
        'nominal_source_time': {'start': 1800, 'step': '1/25', 'original_pts_preserved_separately': True},
        'calibration': 'Provisional existing CLI defaults, not recovered prior tuning.',
        'camera': 'Fixed manual framing; no ball detector, tracking or owner identity inference.',
        'color': 'Common limited BT.709 assumption when unspecified; full BGR to limited BT.709 export.',
        'weight': {'path': str(weight), 'bytes': weight.stat().st_size, 'sha256': digest(weight)},
        'worker_sha256': digest(Path(__file__)),
        'spec_sha256': digest(Path('docs/specs/dewarped-upscaling-comparison.md')),
        'git_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'ffmpeg': subprocess.check_output(['ffmpeg', '-version'], text=True).splitlines()[0],
        'runs': [],
    }
    manifest = args.output / 'run.json'
    started = time.monotonic()
    try:
        import cv2
        import numpy as np
        import torch
        from spandrel import ImageModelDescriptor, ModelLoader
        torch.set_num_threads(2)
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA0 unavailable; no fallback.')
        report['environment'] = {k: importlib.metadata.version(k) for k in
                                 ('torch', 'torchvision', 'spandrel', 'safetensors', 'einops', 'opencv-python')}
        report['gpu'] = torch.cuda.get_device_name(0)
        report['source_probe'] = probe(args.source)
        pts = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-read_intervals', '1800%+15', '-select_streams', 'v:0',
            '-show_frames', '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json',
            str(args.source)], text=True))['frames']
        report['source_frame_pts'] = [f['best_effort_timestamp_time'] for f in pts
                                      if 1800 <= float(f['best_effort_timestamp_time']) < 1802]
        if not report['source_frame_pts']:
            raise ValueError('No source PTS in the selected interval.')
        sample = args.scratch / 'normalized.mkv'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-ss', '1800', '-i', str(args.source),
                        '-t', '2', '-map', '0:v:0', '-map', '0:a:0?', '-vf',
                        'fps=25,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                        '-c:v', 'ffv1', '-threads', '2', '-c:a', 'pcm_s16le', str(sample)], check=True)
        report['normalized_probe'] = probe(sample, frames=True)
        video = next(s for s in report['normalized_probe']['streams'] if s['codec_type'] == 'video')
        count = int(video['nb_read_frames'])
        if not 1 <= count <= 60 or (video['width'], video['height']) != (1024, 1024):
            raise ValueError('Source exceeds the specified pilot dimensions/frame count.')
        duration = count / 25
        audio = args.scratch / 'common-audio.m4a'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(sample), '-vn', '-t', str(duration),
                        '-c:a', 'aac', str(audio)], check=True)
        vertical = math.degrees(2 * math.atan(360 / 640))
        views = [('wide', 'cylindrical', 1024, 576, 170, 100),
                 ('local', 'flat', 640, 360, 90, vertical)]
        model = ModelLoader().load_from_file(str(weight))
        if not isinstance(model, ImageModelDescriptor) or model.scale != 2:
            raise ValueError('Expected the explicitly selected native 2x architecture.')
        model = model.to(device='cuda:0').eval()
        if model.supports_half:
            model.half()
        report['dtype'] = 'float16' if model.supports_half else 'float32'
        report['tiling'] = {'core': 256, 'context': 32, 'device': 'cuda:0', 'batch': 1}
        deadline = time.monotonic() + 600
        common_audio = None
        panels = []
        for view, projection, width, height, horizontal, vertical in views:
            filt = (f'rotate=-15*PI/180,v360=input=fisheye:output={projection}:ih_fov=180:iv_fov=180:'
                    f'h_fov={horizontal}:v_fov={vertical}:yaw=0:pitch=25:w={width}:h={height}:'
                    'interp=lanczos,setsar=1')
            corrected = args.scratch / (view + '.mkv')
            tick = time.monotonic()
            subprocess.run(['ffmpeg', '-v', 'error', '-n', '-filter_threads', '2', '-i', str(sample),
                            '-map', '0:v:0', '-vf', filt, '-c:v', 'ffv1', '-threads', '2',
                            str(corrected)], check=True)
            dewarp_seconds = time.monotonic() - tick
            common_input = None
            for upscale in ('lanczos', 'x2plus'):
                name = view + '-' + upscale
                item = {'name': name, 'status': 'running', 'filter': filt,
                        'input_shape': [width, height], 'output_shape': [width * 2, height * 2],
                        'dewarp_seconds': dewarp_seconds, 'frames': 0, 'processing_seconds': 0.0}
                report['runs'].append(item)
                manifest.write_text(json.dumps(report, indent=2) + '\n')
                begin = time.monotonic()
                if upscale == 'x2plus':
                    torch.cuda.synchronize()
                    torch.cuda.reset_peak_memory_stats()
                partial = args.scratch / (name + '.mp4')
                log = (args.scratch / (name + '-encode.log')).open('w')
                encoder = subprocess.Popen([
                    'ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s',
                    f'{width*2}x{height*2}', '-r', '25', '-i', 'pipe:0', '-i', str(audio),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'libx264', '-preset', 'fast',
                    '-crf', '18', '-threads', '2', '-vf',
                    'scale=in_range=full:out_range=limited:out_color_matrix=bt709',
                    '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy',
                    '-t', str(duration), '-movflags', '+faststart', str(partial)],
                    stdin=subprocess.PIPE, stderr=log)
                capture = cv2.VideoCapture(str(corrected))
                sequence = hashlib.sha256()

                def infer(tile):
                    tensor = torch.from_numpy(tile[:, :, ::-1].copy()).permute(2, 0, 1).unsqueeze(0)
                    tensor = tensor.to('cuda:0', dtype=torch.float16 if model.supports_half else torch.float32).div_(255)
                    with torch.inference_mode():
                        value = model(tensor).clamp(0, 1)
                    if not torch.isfinite(value).all():
                        raise FloatingPointError('Non-finite output; no precision fallback.')
                    return (value[0].float().cpu().numpy().transpose(1, 2, 0)[:, :, ::-1] * 255).round().astype(np.uint8)

                try:
                    while True:
                        ok, frame = capture.read()
                        if not ok:
                            break
                        if item['frames'] >= count or time.monotonic() >= deadline:
                            raise TimeoutError('Frame/deadline bound exceeded.')
                        sequence.update(frame.tobytes())
                        tick = time.monotonic()
                        result = (tiled(frame, 2, infer, deadline=deadline) if upscale == 'x2plus'
                                  else cv2.resize(frame, (width*2, height*2), interpolation=cv2.INTER_LANCZOS4))
                        item['processing_seconds'] += time.monotonic() - tick
                        if item['frames'] in (0, count // 2, count - 1):
                            cv2.imwrite(str(args.output / f'{name}-frame-{item["frames"]:03d}.png'), result)
                        if item['frames'] == count // 2:
                            panel = cv2.resize(result, (640, 360), interpolation=cv2.INTER_AREA)
                            panel = cv2.copyMakeBorder(panel, 36, 0, 0, 0, cv2.BORDER_CONSTANT)
                            cv2.putText(panel, name, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, .7, (255,255,255), 1)
                            panels.append(panel)
                        encoder.stdin.write(result.tobytes())
                        item['frames'] += 1
                        if item['frames'] % 10 == 0:
                            print(f'{name}: {item["frames"]}/{count}', flush=True)
                    encoder.stdin.close()
                    if encoder.wait(timeout=60):
                        raise RuntimeError('Encoder failed; see task log.')
                finally:
                    capture.release()
                    if encoder.poll() is None:
                        encoder.terminate()
                        encoder.wait(timeout=10)
                    log.close()
                item.update(elapsed_seconds=time.monotonic()-begin, decoded_input_sha256=sequence.hexdigest())
                if upscale == 'x2plus':
                    item.update(cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                                cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved())
                if common_input is None:
                    common_input = item['decoded_input_sha256']
                if item['frames'] != count or item['decoded_input_sha256'] != common_input:
                    raise ValueError('Within-view input hashes/frame counts differ.')
                item['probe'] = probe(partial, frames=True)
                stream = next(s for s in item['probe']['streams'] if s['codec_type'] == 'video')
                if (int(stream['nb_read_frames']) != count or
                        (stream['width'], stream['height']) != (width*2, height*2) or
                        abs(float(stream['duration']) - duration) > .04 + 1e-6):
                    raise ValueError('Export dimensions/frame count/video duration mismatch.')
                audio_hash = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(partial),
                    '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-'], text=True).strip()
                if common_audio is None:
                    common_audio = audio_hash
                if audio_hash != common_audio:
                    raise ValueError('Encoded audio differs.')
                subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(partial), '-f', 'null', '-'], check=True)
                final = args.output / partial.name
                partial.rename(final)
                item.update(status='complete', output_sha256=digest(final), output_bytes=final.stat().st_size,
                            encoded_audio_sha256=audio_hash, decode_exit_code=0)
                manifest.write_text(json.dumps(report, indent=2) + '\n')
                print(json.dumps({k: item.get(k) for k in ('name', 'frames', 'elapsed_seconds', 'cuda_peak_allocated_bytes')}), flush=True)
        cv2.imwrite(str(args.output / 'comparison.png'), np.concatenate([
            np.concatenate(panels[:2], axis=1), np.concatenate(panels[2:], axis=1)], axis=0))
        if digest(args.source) != report['source_sha256'] or digest(weight) != report['weight']['sha256']:
            raise ValueError('Source/weights changed.')
        report.update(status='complete', normalized_frames=count, duration=duration)
    except Exception as error:
        report['error'] = repr(error)
        raise
    finally:
        report['elapsed_seconds'] = time.monotonic() - started
        manifest.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
