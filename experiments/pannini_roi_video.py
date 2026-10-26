"""Bounded moving examples of Pannini viewport then native x2plus, via Nexo."""
import sys
sys.dont_write_bytecode = True
import time
PROCESS_STARTED = time.monotonic()
import argparse
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import tempfile
import numpy as np
import pannini_roi_order as base

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'futbol-pannini-roi-video-v1'
CONFIG = ROOT / 'experiments/configs/pannini-roi-video-20261025.json'


def validate_inputs(manifest, guard):
    if len(manifest['clips']) != 3 or manifest['export_fps'] != 25:
        raise ValueError('Pilot clip bounds changed')
    for clip_index, clip in enumerate(manifest['clips']):
        if clip['name'] != 'clip-%02d' % clip_index:
            raise ValueError('Unexpected clip name/order')
        frames = clip['frames']
        if len(frames) != 50:
            raise ValueError('Expected exactly 50 frames per clip')
        for index, frame in enumerate(frames):
            guard()
            if frame['index'] != index or base.sha(frame['path']) != frame['sha256']:
                raise ValueError('Frame order/hash changed')
            if index and not 0 < frame['source_pts'] - frames[index-1]['source_pts'] <= .2:
                raise ValueError('Discontinuous source PTS')


class VideoSink:
    """One bounded CPU encoder; callers publish only after both sinks finish."""
    def __init__(self, path, guard, width=1280, height=720, fps=25):
        self.path, self.guard = Path(path), guard
        self.shape = (height, width, 3)
        self.frames = 0
        self.log = self.path.with_suffix('.log').open('xb')
        argv = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
                '-threads', '2', '-filter_threads', '2', '-f', 'rawvideo',
                '-pixel_format', 'bgr24', '-video_size', f'{width}x{height}',
                '-framerate', str(fps), '-i', 'pipe:0', '-an', '-c:v', 'libx264',
                '-threads', '2', '-preset', 'fast', '-crf', '16', '-pix_fmt',
                'yuv420p', '-movflags', '+faststart', str(path)]
        self.argv = argv
        try:
            self.process = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                            stdout=subprocess.DEVNULL, stderr=self.log)
            os.set_blocking(self.process.stdin.fileno(), False)
        except BaseException:
            self.log.close()
            raise

    def write(self, image):
        self.guard()
        if image.shape != self.shape or image.dtype != np.uint8:
            raise ValueError('Unexpected export frame')
        pending = memoryview(image.tobytes())
        descriptor = self.process.stdin.fileno()
        while pending:
            self.guard()
            if not select.select([], [descriptor], [], .1)[1]:
                continue
            try:
                written = os.write(descriptor, pending)
            except BlockingIOError:
                continue
            if not written:
                raise BrokenPipeError('Encoder pipe closed')
            pending = pending[written:]
        self.frames += 1

    def finish(self, expected):
        if self.frames != expected:
            raise ValueError('Incomplete encoder input')
        self.process.stdin.close()
        while True:
            self.guard()
            try:
                code = self.process.wait(timeout=.2)
                break
            except subprocess.TimeoutExpired:
                pass
        self.log.close()
        self.guard()
        if code or not self.path.is_file() or self.path.stat().st_size >= 8*1024**2:
            raise RuntimeError('Encoder failed or exceeded viewer file bound')

    def abort(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        try:
            self.process.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        self.log.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    os.environ.update(TMPDIR=str(base.TMP), TMP=str(base.TMP), TEMP=str(base.TMP),
                      TORCH_HOME=str(base.TMP/'torch-cache'),
                      XDG_CACHE_HOME=str(base.TMP/'xdg-cache'),
                      PYTHONDONTWRITEBYTECODE='1', npm_config_cache=str(base.TMP/'npm-cache'))
    signal.signal(signal.SIGTERM, base.stop_handler)
    signal.signal(signal.SIGINT, base.stop_handler)
    deadline = PROCESS_STARTED + 280
    guard = lambda: base.check(deadline)
    config = json.loads(CONFIG.read_text())
    lock = json.loads((ROOT/'experiments/configs/pannini-roi-environment.json').read_text())
    versions = base.verify_environment(lock)
    guard()
    if base.sha(config['inputs']) != config['inputs_sha256']:
        raise ValueError('Input manifest changed')
    inputs = json.loads(Path(config['inputs']).read_text())
    validate_inputs(inputs, guard)
    geometry = json.loads((ROOT/'experiments/configs/pannini-roi-order-20261025.json').read_text())
    if base.sha(geometry['weights']) != geometry['input_hashes'][geometry['weights']]:
        raise ValueError('Model weights changed')
    if geometry['roi'] != [320, 140, 640, 360]:
        raise ValueError('Viewport changed')
    if args.check:
        print(json.dumps(dict(status='validated_cpu_only', clips=3, frames=150,
                              versions=versions, gpu_initialized=False)))
        return
    request = os.environ.get('NEXO_GPU_REQUEST_ID', '')
    if (os.environ.get('NEXO_GPU_PROJECT') != 'futbol-beelup-auto'
            or os.environ.get('NEXO_GPU_PROFILE') != PROFILE
            or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', request)):
        parser.error('Submit this reviewed worker through Nexo')
    out = Path(config['output_parent'])/request
    out.mkdir(parents=True, exist_ok=False)
    if out.stat().st_dev != base.TMP.stat().st_dev:
        raise ValueError('Atomic staging requires the same filesystem')
    report = dict(status='running', request=request, profile=PROFILE, versions=versions,
                  config=config, clips=[], errors=[], device='cuda:0',
                  geometry='FP32 bicubic grid_sample align_corners=False zeros',
                  model='RealESRGAN_x2plus native2x FP16, global256/context32',
                  export='CPU libx264 CRF16 yuv420p 25fps; silent viewing exports',
                  timing='Each export frame maps to recorded source PTS; source VFR')
    progress = out/'run.json'
    base.atomic_json(progress, report)
    torch = None
    try:
        guard()
        import cv2
        import torch
        from spandrel import ImageModelDescriptor, ModelLoader
        torch.set_num_threads(2)
        cv2.setNumThreads(2)
        guard()
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable; no fallback')
        report['gpu'] = torch.cuda.get_device_name(0)
        torch.cuda.set_per_process_memory_fraction(min(1., 2304*1024**2 /
            torch.cuda.get_device_properties(0).total_memory), 0)
        tick = time.monotonic()
        model = ModelLoader().load_from_file(geometry['weights'])
        if not isinstance(model, ImageModelDescriptor) or model.scale != 2 or not model.supports_half:
            raise ValueError('Expected native x2plus with FP16 support')
        model = model.to(device='cuda:0').half().eval()
        torch.cuda.synchronize()
        report['model_load_seconds'] = time.monotonic()-tick
        guard()
        torch.cuda.reset_peak_memory_stats()
        mx, my = base.view_maps(np.array(geometry['basis_columns']), (0, 0, 1280, 720))
        roi = tuple(geometry['roi'])
        rx, ry, rw, rh = roi

        def remap(image, map_x, map_y):
            guard()
            h, w = image.shape[:2]
            source = torch.from_numpy(image.copy()).permute(2, 0, 1).unsqueeze(0).to('cuda:0', dtype=torch.float32)/255
            grid = np.stack([(map_x+.5)*2/w-1, (map_y+.5)*2/h-1], axis=-1)
            field = torch.from_numpy(grid).unsqueeze(0).to('cuda:0', dtype=torch.float32)
            with torch.inference_mode():
                value = torch.nn.functional.grid_sample(source, field, mode='bicubic',
                    padding_mode='zeros', align_corners=False)
            if not torch.isfinite(value).all():
                raise FloatingPointError('Non-finite geometric output')
            return value.clamp(0, 1).mul(255).round().byte()[0].permute(1, 2, 0).cpu().numpy()

        def infer(tile):
            guard()
            tensor = torch.from_numpy(tile[:, :, ::-1].copy()).permute(2, 0, 1).unsqueeze(0).to('cuda:0', dtype=torch.float16)/255
            with torch.inference_mode():
                value = model(tensor)
            if not torch.isfinite(value).all():
                raise FloatingPointError('Non-finite model output')
            return value.clamp(0, 1).mul(255).round().byte()[0].permute(1, 2, 0).flip(2).cpu().numpy()

        for clip in inputs['clips']:
            guard()
            record = dict(name=clip['name'], status='running', frames=[], outputs=[])
            report['clips'].append(record)
            with tempfile.TemporaryDirectory(dir=base.TMP, prefix=request+'-') as stage:
                stage = Path(stage)
                sinks = []
                try:
                    for label in ('reference', 'x2plus'):
                        sinks.append(VideoSink(stage/(clip['name']+'-'+label+'.mp4'), guard))
                    for selected in clip['frames']:
                        guard()
                        tick = time.monotonic()
                        image = cv2.imread(selected['path'])
                        if image is None or image.shape != (1024, 1024, 3):
                            raise ValueError('Unexpected source frame')
                        read_seconds = time.monotonic()-tick
                        tick = time.monotonic()
                        def reader(box):
                            left, top, right, bottom = box
                            return remap(image, mx[top:bottom, left:right], my[top:bottom, left:right])
                        enhanced, stats = base.sr_region(1280, 720, roi, reader, infer, guard)
                        pipeline_seconds = time.monotonic()-tick
                        tick = time.monotonic()
                        native = remap(image, mx[ry:ry+rh, rx:rx+rw], my[ry:ry+rh, rx:rx+rw])
                        reference = cv2.resize(native, (1280, 720), interpolation=cv2.INTER_LANCZOS4)
                        reference_seconds = time.monotonic()-tick
                        tick = time.monotonic()
                        for sink, value in zip(sinks, (reference, enhanced)):
                            sink.write(value)
                            if selected['index'] in (0, 49):
                                path = stage/(sink.path.stem+'-'+str(selected['index'])+'.png')
                                if not cv2.imwrite(str(path), value):
                                    raise OSError('PNG write failed')
                        record['frames'].append(dict(index=selected['index'], source_pts=selected['source_pts'],
                            source_read_seconds=read_seconds, pipeline_seconds=pipeline_seconds,
                            reference_seconds=reference_seconds, export_write_seconds=time.monotonic()-tick, **stats))
                        report['elapsed_seconds'] = time.monotonic()-PROCESS_STARTED
                        base.atomic_json(progress, report)
                    tick = time.monotonic()
                    for sink in sinks:
                        sink.finish(50)
                    record['encoder_finalize_seconds'] = time.monotonic()-tick
                    guard()
                    for path in sorted(stage.iterdir()):
                        if path.suffix not in ('.mp4', '.png'):
                            continue
                        if path.stat().st_size >= 8*1024**2:
                            raise RuntimeError('Viewer file bound exceeded')
                        target = out/path.name
                        os.replace(path, target)
                        record['outputs'].append(dict(file=target.name, sha256=base.sha(target), bytes=target.stat().st_size))
                    guard()
                    record['status'] = 'completed'
                    base.atomic_json(progress, report)
                    print(clip['name']+' completed: 50 frames', flush=True)
                finally:
                    for sink in sinks:
                        sink.abort()
                    if record['status'] != 'completed':
                        record['encoder_errors'] = {
                            sink.path.name: sink.path.with_suffix('.log').read_text(errors='replace')[-4000:]
                            for sink in sinks}
        base.complete(report, guard)
    except (base.Cancelled, TimeoutError) as error:
        report['status'] = 'cancelled' if isinstance(error, base.Cancelled) else 'budget_exhausted'
        report['errors'].append(str(error))
    except Exception as error:
        report['status'] = 'failed'
        report['errors'].append(type(error).__name__+': '+str(error))
    finally:
        for record in report['clips']:
            if record['status'] != 'completed':
                record['status'] = report['status']
        report['elapsed_seconds'] = time.monotonic()-PROCESS_STARTED
        report['peak_rss_kib'] = __import__('resource').getrusage(__import__('resource').RUSAGE_SELF).ru_maxrss
        if torch is not None and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
            report['cuda_peak_reserved_bytes'] = torch.cuda.max_memory_reserved()
        base.atomic_json(progress, report)
    if report['status'] != 'completed':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
