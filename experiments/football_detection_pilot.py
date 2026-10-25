"""Bounded first detector baseline: ten source seconds, at most 80 samples/model."""
import argparse
import fcntl
import gc
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(8*1024**2), b''):
            digest.update(chunk)
    return digest.hexdigest()


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
                                               '-show_format', '-of', 'json', str(path)], text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('source', 'weights', 'output', 'scratch'):
        parser.add_argument('--'+flag, required=True, type=Path)
    args = parser.parse_args()
    temporary = (Path.home()/'home.codex/tmp').resolve()
    if any(Path(os.environ.get(key, '')).resolve() != temporary for key in ('TMPDIR', 'TMP', 'TEMP')):
        raise ValueError('Use the mandated temporary root.')
    if temporary not in args.scratch.resolve().parents:
        raise ValueError('Task scratch outside temporary root.')
    root = Path(os.environ['FUTBOL_DATA_DIR']).resolve()
    if root not in args.output.resolve().parents:
        raise ValueError('Output outside configured data root.')
    lock = (temporary/'futbol-gpu-0.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    args.output.mkdir(parents=True, exist_ok=False)
    report = {'status': 'incomplete', 'source': str(args.source), 'source_sha256': sha256(args.source),
              'source_interval': [1800, 1810], 'sample_fps': 8, 'device': 'cuda:0',
              'spec': 'docs/specs/football-event-pilot.md', 'runs': [],
              'limitations': 'Object detection only; not a goal, action, score or owner-identity classifier.'}
    start = time.monotonic()
    try:
        import cv2
        import numpy as np
        import torch
        from ultralytics import YOLO
        torch.set_num_threads(2)
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable; no fallback.')
        info = probe(args.source)
        stream = next(s for s in info['streams'] if s['codec_type'] == 'video')
        width, height = stream['width'], stream['height']
        report.update(source_stream=stream, torch=torch.__version__, gpu=torch.cuda.get_device_name(0))
        audio = args.scratch/'detection-audio.m4a'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-ss', '1800', '-i', str(args.source),
                        '-t', '10', '-vn', '-c:a', 'aac', str(audio)], check=True)
        deadline = time.monotonic()+600
        common = None
        for name in ('player', 'ball'):
            tick = time.monotonic()
            weight = args.weights/f'football-{name}-detection.pt'
            model = YOLO(str(weight), task='detect')
            metadata = (model.ckpt or {}).get('train_args', {})
            item = {'name': name, 'weights_sha256': sha256(weight), 'weights_bytes': weight.stat().st_size,
                    'classes': model.names, 'status': 'running', 'frames': 0, 'detections': [],
                    'training_metadata': {k: metadata.get(k) for k in ('epochs', 'imgsz', 'task')},
                    'inference': {'imgsz': 1280, 'confidence': .25, 'half': True, 'batch': 1}}
            report['runs'].append(item)
            torch.cuda.reset_peak_memory_stats()
            decoded = hashlib.sha256()
            video = args.scratch/f'{name}-detections.mp4'
            log = (args.scratch/f'{name}-video.log').open('w')
            decoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', '1800', '-i', str(args.source),
                                        '-t', '10', '-vf', 'fps=8', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                                       stdout=subprocess.PIPE, stderr=log)
            encoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                                        '-s', f'{width}x{height}', '-r', '8', '-i', 'pipe:0', '-i', str(audio),
                                        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'libx264', '-crf', '20',
                                        '-preset', 'fast', '-threads', '2', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
                                        '-shortest', '-movflags', '+faststart', str(video)],
                                       stdin=subprocess.PIPE, stderr=log)
            try:
                while True:
                    raw = decoder.stdout.read(width*height*3)
                    if not raw:
                        break
                    if len(raw) != width*height*3 or item['frames'] >= 80 or time.monotonic() >= deadline:
                        raise RuntimeError('Frame/deadline bound exceeded or truncated frame.')
                    decoded.update(raw)
                    frame = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3).copy()
                    result = model.predict(frame, device=0, imgsz=1280, conf=.25,
                                           half=True, verbose=False, save=False)[0]
                    boxes = result.boxes
                    observations = []
                    for bounds, confidence, class_id in zip(boxes.xyxy.cpu().tolist(),
                            boxes.conf.cpu().tolist(), boxes.cls.cpu().tolist()):
                        label = model.names[int(class_id)]
                        observations.append({'class': label, 'class_id': int(class_id),
                                             'confidence': confidence, 'xyxy': bounds})
                        x0,y0,x1,y1 = map(int, bounds)
                        cv2.rectangle(frame, (x0,y0), (x1,y1), (0,220,255), 2)
                        cv2.putText(frame, f'{label} {confidence:.2f}', (x0,max(15,y0-4)),
                                    cv2.FONT_HERSHEY_SIMPLEX, .45, (0,220,255), 1)
                    index = item['frames']
                    item['detections'].append({'frame': index, 'nominal_source_seconds': 1800+index/8,
                                                'observations': observations})
                    if index in (0, 39, 78):
                        cv2.imwrite(str(args.output/f'{name}-frame-{index:03d}.png'), frame)
                    encoder.stdin.write(frame.tobytes())
                    item['frames'] += 1
                    if item['frames'] % 20 == 0:
                        print(f'{name}: {item["frames"]} sampled frames', flush=True)
                if decoder.wait(timeout=20):
                    raise RuntimeError('Decoder failed.')
                encoder.stdin.close()
                if encoder.wait(timeout=60):
                    raise RuntimeError('Encoder failed.')
            finally:
                for process in (decoder, encoder):
                    if process.poll() is None:
                        process.terminate()
                        process.wait(timeout=10)
                log.close()
            torch.cuda.synchronize()
            item.update(elapsed_seconds=time.monotonic()-tick, decoded_input_sha256=decoded.hexdigest(),
                        cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                        cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved())
            if common is None:
                common = item['decoded_input_sha256']
            if item['decoded_input_sha256'] != common or not 1 <= item['frames'] <= 80:
                raise ValueError('Input sequence mismatch or invalid frame count.')
            subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(video), '-f', 'null', '-'], check=True)
            target = args.output/video.name
            video.rename(target)
            item.update(status='complete', output=str(target), probe=probe(target),
                        frames_with_detections=sum(bool(f['observations']) for f in item['detections']))
            del result, boxes, model
            gc.collect()
            torch.cuda.empty_cache()
            (args.output/'detections.json').write_text(json.dumps(report, indent=2)+'\n')
            print(json.dumps({k: item[k] for k in ('name','frames','frames_with_detections','elapsed_seconds')}), flush=True)
        if sha256(args.source) != report['source_sha256']:
            raise ValueError('Source changed.')
        report['status'] = 'complete'
    except Exception as error:
        report['error'] = repr(error)
        raise
    finally:
        report['elapsed_seconds'] = time.monotonic()-start
        (args.output/'detections.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
