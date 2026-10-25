"""One authorized 600-second wide fisheye/x2plus render with explicit GPU codecs."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import time

from upscale_pilot import digest, probe


FILTER = ('hwdownload,format=nv12,'
          'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
          'rotate=-15*PI/180,'
          'v360=input=fisheye:output=cylindrical:ih_fov=180:iv_fov=180:'
          'h_fov=170:v_fov=100:yaw=0:pitch=25:w=1024:h=576:interp=lanczos,'
          'setsar=1,fps=25,format=bgr24')


def clock_start(originals, target='20260914202000'):
    """Map the URL's START label, never its END label or page title, to media."""
    offset = 0.0
    for row in originals:
        match = re.search(r'(?:^|[/.])cam\.\d+\.(\d{14})\.(\d{14})\.', row['url'])
        if not match:
            raise ValueError('Original URL has no unambiguous clock labels.')
        if match[1] == target:
            return round(offset, 6), row['file'], row['url']
        duration = float(row['media']['format']['duration'])
        if not 0 < duration <= 301:
            raise ValueError('Unexpected original duration.')
        offset += duration
    raise ValueError('Requested original start clock is absent.')


def decoder(source, start, frames):
    return ['ffmpeg', '-v', 'error', '-hwaccel', 'cuda', '-hwaccel_device', '0',
            '-hwaccel_output_format', 'cuda', '-ss', str(start), '-i', str(source),
            '-t', '600', '-an', '-filter_threads', '2', '-vf', FILTER,
            '-frames:v', str(frames), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']


def infer(frame, model, torch, np):
    tensor = torch.from_numpy(frame[:, :, ::-1].copy()).permute(2, 0, 1).unsqueeze(0)
    tensor = tensor.to('cuda:0', dtype=torch.float16).div_(255)
    with torch.inference_mode():
        result = model(tensor).clamp(0, 1)
    if not torch.isfinite(result).all():
        raise FloatingPointError('Non-finite model output; no fallback.')
    return (result[0].float().cpu().numpy().transpose(1, 2, 0)[:, :, ::-1] * 255).round().astype(np.uint8)


def atomic_json(path, value, scratch):
    temporary = scratch / (path.name + '.next')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('benchmark', 'render'))
    for name in ('source', 'weights', 'output', 'scratch'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    temporary = (Path.home() / 'home.codex/tmp').resolve()
    root = Path(os.environ['FUTBOL_DATA_DIR']).resolve()
    if any(Path(os.environ.get(k, '')).resolve() != temporary for k in ('TMPDIR', 'TMP', 'TEMP')):
        parser.error('Use the mandated temporary root.')
    if temporary not in args.scratch.resolve().parents or not args.scratch.is_dir():
        parser.error('Task scratch must already exist under the temporary root.')
    if root not in args.output.resolve().parents:
        parser.error('Output must be under the configured data root.')
    if args.mode == 'benchmark':
        args.output.mkdir(parents=True, exist_ok=False)
    if not args.output.is_dir() or args.output.stat().st_dev != args.scratch.stat().st_dev:
        parser.error('This worker requires scratch and outputs on the same filesystem for atomic status writes.')
    lock = (temporary / 'futbol-gpu-0.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    original_metadata = args.source.parent / 'originals.json'
    start, original, url = clock_start(json.loads(original_metadata.read_text()))
    weight = args.weights / 'RealESRGAN_x2plus.pth'
    report = {'status': 'starting', 'mode': args.mode, 'source': str(args.source.resolve()),
              'source_sha256': digest(args.source), 'original_metadata_sha256': digest(original_metadata),
              'source_start': start, 'source_duration': 600, 'nominal_clock': ['20:20', '20:30'],
              'clock_mapping': 'Sum preceding original container durations; nominal labels differ slightly from media duration.',
              'target_original': original, 'target_original_url': url,
              'weight_sha256': digest(weight), 'worker_sha256': digest(Path(__file__)),
              'spec_sha256': digest(Path('docs/specs/ten-minute-fisheye-upscaling.md')),
              'git_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
              'geometry_filter': FILTER, 'input_shape': [1024,576], 'output_shape': [2048,1152],
              'fps': 25, 'inference': 'native full-frame x2plus FP16, batch1, cuda:0; no tiling/fallback',
              'gpu_stages': ['NVDEC decode', 'x2plus CUDA0 inference', 'NVENC H.264 encode'],
              'cpu_stages': ['v360 geometry', 'color conversion', 'host/device transfers', 'audio/mux'],
              'calibration': 'Provisional short-pilot settings; not exact lens calibration.',
              'frames': 0, 'chunks': [], 'started_unix': time.time()}
    status = args.output / ('benchmark.json' if args.mode == 'benchmark' else 'progress.json')
    if status.exists():
        raise ValueError('Refusing to overwrite an existing run status.')
    begin = time.monotonic()
    active_decoder = active_encoder = None
    handles = []
    def terminated(number, frame):
        raise TimeoutError(f'External termination signal {number}.')
    signal.signal(signal.SIGTERM, terminated)
    try:
        import cv2
        import numpy as np
        import torch
        from spandrel import ImageModelDescriptor, ModelLoader
        torch.set_num_threads(2)
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable; no fallback.')
        model = ModelLoader().load_from_file(str(weight))
        if not isinstance(model, ImageModelDescriptor) or model.scale != 2 or not model.supports_half:
            raise ValueError('Selected model must support native 2x FP16.')
        model = model.to('cuda:0').half().eval()
        report.update(torch=torch.__version__, gpu=torch.cuda.get_device_name(0))
        torch.cuda.reset_peak_memory_stats()
        if args.mode == 'benchmark':
            raw = subprocess.check_output(decoder(args.source, start, 3), timeout=60)
            if len(raw) != 3 * 1024 * 576 * 3:
                raise ValueError('Expected exactly three benchmark frames.')
            timings = []
            for index in range(3):
                frame = np.frombuffer(raw[index*1024*576*3:(index+1)*1024*576*3], dtype=np.uint8).reshape(576,1024,3)
                tick = time.monotonic()
                result = infer(frame, model, torch, np)
                timings.append(time.monotonic()-tick)
                cv2.imwrite(str(args.output / f'benchmark-frame-{index}.png'), result)
            report.update(status='complete', frames=3, frame_seconds=timings,
                          warm_seconds_per_frame=sum(timings[1:])/2,
                          estimated_15000_frame_seconds=sum(timings[1:])/2*15000)
        else:
            benchmark = json.loads((args.output / 'benchmark.json').read_text())
            if benchmark['status'] != 'complete' or any(benchmark[k] != report[k] for k in
                    ('source_sha256','weight_sha256','worker_sha256','source_start','spec_sha256')):
                raise ValueError('Benchmark/configuration identity mismatch.')
            chunks = args.output / 'chunks'
            chunks.mkdir(exist_ok=False)
            log = (args.scratch / 'decoder.log').open('w'); handles.append(log)
            active_decoder = subprocess.Popen(decoder(args.source, start, 15000), stdout=subprocess.PIPE, stderr=log)
            deadline = time.monotonic() + 8*3600
            sequence = hashlib.sha256()
            report['status'] = 'running'
            def checkpoint():
                elapsed = time.monotonic()-begin
                rate = report['frames']/elapsed if elapsed else 0
                report.update(elapsed_seconds=elapsed, processed_source_seconds=report['frames']/25,
                              frames_per_second=rate,
                              estimated_remaining_seconds=(15000-report['frames'])/rate if rate else None,
                              cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                              cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                              python_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                              updated_unix=time.time())
                atomic_json(status, report, args.scratch)
            checkpoint()
            while report['frames'] < 15000:
                index = len(report['chunks'])
                partial = args.scratch / f'chunk-{index:03d}.mp4'
                log = (args.scratch / f'chunk-{index:03d}-encode.log').open('w'); handles.append(log)
                active_encoder = subprocess.Popen([
                    'ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                    '-s', '2048x1152', '-r', '25', '-i', 'pipe:0', '-an', '-filter_threads', '2',
                    '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709',
                    '-c:v', 'h264_nvenc', '-gpu', '0', '-preset', 'p5', '-cq', '18', '-b:v', '0',
                    '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart',
                    str(partial)], stdin=subprocess.PIPE, stderr=log)
                for _ in range(250):
                    if time.monotonic() >= deadline:
                        raise TimeoutError('Eight-hour render deadline reached.')
                    raw = active_decoder.stdout.read(1024*576*3)
                    if len(raw) != 1024*576*3:
                        raise RuntimeError('Decoder stopped/truncated before 15000 frames.')
                    sequence.update(raw)
                    frame = np.frombuffer(raw, dtype=np.uint8).reshape(576,1024,3)
                    result = infer(frame, model, torch, np)
                    active_encoder.stdin.write(result.tobytes())
                    report['frames'] += 1
                    if report['frames'] in (1, 7500, 15000):
                        cv2.imwrite(str(args.output / f'render-frame-{report["frames"]:05d}.png'), result)
                    if report['frames'] % 25 == 0:
                        checkpoint()
                        print(json.dumps({k:report[k] for k in ('frames','processed_source_seconds','elapsed_seconds','estimated_remaining_seconds')}),flush=True)
                active_encoder.stdin.close()
                if active_encoder.wait(timeout=60):
                    raise RuntimeError('Chunk encoder failed.')
                active_encoder = None
                info = probe(partial, frames=True)
                video = next(s for s in info['streams'] if s['codec_type'] == 'video')
                if int(video['nb_read_frames']) != 250 or (video['width'],video['height']) != (2048,1152):
                    raise ValueError('Chunk frame/shape contract failed.')
                target = chunks / partial.name
                partial.replace(target)
                report['chunks'].append({'file':str(target), 'frames':250, 'sha256':digest(target)})
                checkpoint()
            if active_decoder.stdout.read(1) or active_decoder.wait(timeout=30):
                raise RuntimeError('Decoder produced excess frames or failed.')
            active_decoder = None
            report['status'] = 'verifying'
            report['decoded_input_sha256'] = sequence.hexdigest()
            checkpoint()
            del model
            torch.cuda.empty_cache()
            listing = args.scratch / 'chunks.txt'
            # Absolute chunk paths are necessary: the list lives in task scratch.
            listing.write_text(''.join(f"file '{c['file']}'\n" for c in report['chunks']))
            audio = args.scratch / 'selected-audio.m4a'
            subprocess.run(['ffmpeg','-v','error','-n','-ss',str(start),'-i',str(args.source),
                            '-t','600','-vn','-c:a','aac',str(audio)],check=True,timeout=120)
            final = args.output / 'match-35379808-2026-09-14-2020-2030-x2plus.mp4'
            subprocess.run(['ffmpeg','-v','error','-n','-f','concat','-safe','0','-i',str(listing),
                            '-i',str(audio),'-map','0:v:0','-map','1:a:0','-c','copy','-t','600',
                            '-movflags','+faststart',str(final)],check=True,timeout=120)
            info = probe(final, frames=True)
            video = next(s for s in info['streams'] if s['codec_type'] == 'video')
            if int(video['nb_read_frames']) != 15000 or abs(float(video['duration'])-600) > .04:
                raise ValueError('Final video frame/duration contract failed.')
            subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(final),'-f','null','-'],check=True,timeout=600)
            if digest(args.source) != report['source_sha256'] or digest(weight) != report['weight_sha256']:
                raise ValueError('Source/weight identity changed.')
            report.update(status='complete', output=str(final), output_sha256=digest(final),
                          output_bytes=final.stat().st_size, final_probe=info, decode_exit_code=0)
            checkpoint()
    except BaseException as error:
        report.update(status='failed', error=repr(error))
        raise
    finally:
        for process in (active_encoder, active_decoder):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=10)
        for handle in handles:
            handle.close()
        report.update(elapsed_seconds=time.monotonic()-begin, updated_unix=time.time())
        if 'torch' in locals() and torch.cuda.is_available():
            report.update(cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved())
        atomic_json(status, report, args.scratch)


if __name__ == '__main__':
    main()
