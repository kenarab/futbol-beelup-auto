"""CPU codec/photometric adapter over the completed full-window observations."""
import argparse
import bisect
import gzip
import json
import math
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import time

import cv2
import numpy as np
from optical_sweep import digest


def shirt(frame, box, maps=None):
    x0, y0, x1, y1 = box
    width, height = x1-x0, y1-y0
    a, b = max(0, int(x0+.2*width)), min(1024, math.ceil(x1-.2*width))
    c, d = max(0, int(y0+.2*height)), min(1024, math.ceil(y0+.58*height))
    crop = (cv2.remap(frame, maps[..., 0], maps[..., 1], cv2.INTER_LINEAR)
            if maps is not None else frame[c:d, a:b])
    if crop.size == 0:
        return (0., 0., 0., 0.)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hue, saturation, value = cv2.split(hsv)
    valid = ~((hue >= 32) & (hue <= 100) & (saturation > 35))
    if maps is not None:
        valid &= maps[..., 0] >= 0
    count = int(valid.sum())
    if count < 8:
        return (0., 0., 0., 0.)
    white = (value > 145) & (saturation < 65)
    dark = value < 115
    chroma = saturation > 95
    return tuple(float((mask & valid).sum())/count for mask in (white, dark, chroma)) + (count/valid.size,)


def prepare(source, output, engine, detections):
    started = time.monotonic()
    approved = Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if output.resolve() == approved.resolve() or not output.resolve().is_relative_to(approved.resolve()):
        raise ValueError('Wrong output root')
    if shutil.disk_usage(approved).free < 10*1024**3:
        raise ValueError('Less than10GiB experiment-disk safety margin')
    metrics = json.loads((source/'export-metrics.json').read_text())
    if metrics['status'] != 'completed' or metrics['frames'] != 22488:
        raise ValueError('Need completed source-window export')
    package = source/'package'
    scene = json.loads((package/'scene.json').read_text())
    with gzip.open(package/'timeline.jsonl.gz', 'rt') as handle:
        timeline = [json.loads(line) for line in handle]
    selected = [math.ceil(k*len(timeline)/1800) for k in range(1800)]
    wanted = set(selected)
    actors = {}
    with gzip.open(package/'actors.jsonl.gz', 'rt') as handle:
        next(handle)
        for index, line in enumerate(handle):
            if index in wanted:
                row = json.loads(line)
                if row['index'] != index or row['source_pts'] != timeline[index]['source_pts']:
                    raise ValueError('Actor/source timing mismatch')
                actors[index] = row
    if len(actors) != 1800:
        raise ValueError('Incomplete actor timeline')
    output.mkdir(parents=True, exist_ok=False)
    map_config = output/'shirt-config.bin'
    raw_metadata = json.loads((detections/'metrics.json').read_text())
    if digest(detections/'detections.jsonl') != raw_metadata['detections_sha256']:
        raise ValueError('Detector observations changed')
    with (detections/'detections.jsonl').open() as handle:
        detector_header = json.loads(next(handle))
        raw_detections = [json.loads(line) for line in handle]
    detector_times = [row['pts'] for row in raw_detections]
    with map_config.open('xb', buffering=4<<20) as stream:
        stream.write(b'TSHTDET1')
        lens = scene['lens']
        stream.write(struct.pack('<6d', *(lens['params'][k] for k in ('cx','cy','f','k1','k2')), lens['circle_radius']))
        for view in detector_header['views']:
            stream.write(np.asarray(view['R'], dtype='<f8').T.tobytes())
        stream.write(struct.pack('<I', 1800))
        for index in selected:
            people = actors[index]['people']
            stream.write(struct.pack('<I', len(people)))
            for person in actors[index]['people']:
                stream.write(struct.pack('<4d', *person['source_box']))
            near = bisect.bisect_left(detector_times, actors[index]['source_pts'])
            near = min(range(max(0,near-1), min(len(detector_times),near+1)), key=lambda i:abs(detector_times[i]-actors[index]['source_pts']))
            if abs(detector_times[near]-actors[index]['source_pts']) > .4:
                raise ValueError('Detector/appearance gap too large')
            observations = raw_detections[near]['detections']
            stream.write(struct.pack('<I', len(observations)))
            for det in observations:
                stream.write(struct.pack('<II5d', det['view'], det['class'], det['confidence'], *det['xyxy']))
    map_file = output/'shirt-maps.bin'
    subprocess.run([str(engine), '--shirt-maps', str(map_config), str(map_file)], check=True, timeout=60)
    maps = np.memmap(map_file, mode='r', dtype='<f4').reshape(-1,8,10,2)
    map_index = 0
    block = output/'observations.bin'
    sample_records, tiles = [], []
    temp = Path.home()/'home.codex/tmp/football-tactics-20261123'
    temp.mkdir(parents=True, exist_ok=True)
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', '-i', str(package/'appearance.mp4'),
               '-an', '-vf', "select='gte(n,ceil(selected_n*22488/1800))'", '-frames:v', '1800',
               '-fps_mode', 'passthrough', '-pix_fmt', 'bgr24', '-f', 'rawvideo', 'pipe:1']
    with (temp/'appearance-decode.log').open('wb', buffering=65536) as log:
        decoder = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log)
        try:
            with block.open('xb', buffering=4<<20) as stream:
                stream.write(b'TACTIN01'+struct.pack('<I', 1800))
                stream.write(struct.pack('<5d', *(scene['goals'][k] for k in ('L', 'W', 'g', 'goal_w', 'goal_h'))))
                for k, index in enumerate(selected):
                    raw = decoder.stdout.read(1024*1024*3)
                    if len(raw) != 1024*1024*3:
                        raise RuntimeError('Incomplete appearance frame')
                    frame = np.frombuffer(raw, np.uint8).reshape(1024, 1024, 3)
                    row, timing = actors[index], timeline[index]
                    stream.write(struct.pack('<ddI', row['source_pts'], timing['presentation_seconds'], len(row['people'])))
                    for j, person in enumerate(row['people']):
                        sample_map = np.asarray(maps[map_index]); map_index += 1
                        appearance = shirt(frame, person['source_box'], sample_map)
                        stream.write(struct.pack('<I11d', person['id'], *person['foot'][:2], *person['source_box'], person['confidence'], *appearance))
                        if k in (120, 450, 900, 1320, 1680) and j < 6:
                            box = np.rint(person['source_box']).astype(int)
                            x0, y0, x1, y1 = np.clip(box, 0, 1023)
                            crop = frame[y0:y1, x0:x1]
                            if not crop.size:
                                continue
                            tile = cv2.resize(crop, (100, 140))
                            torso = cv2.resize(cv2.remap(frame, sample_map[...,0], sample_map[...,1], cv2.INTER_LINEAR), (50, 70))
                            tile[:70, 50:] = torso
                            label = f'{k}:{j} W{appearance[0]:.1f} D{appearance[1]:.1f}'
                            tile = cv2.copyMakeBorder(tile, 0, 25, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
                            cv2.putText(tile, label, (2, 155), cv2.FONT_HERSHEY_SIMPLEX, .28, (240, 240, 240), 1)
                            tiles.append(tile)
                            sample_records.append({'analysis_index': k, 'observation_index': j, 'source_pts': row['source_pts'],
                                                   'source_box': person['source_box'], 'appearance': appearance})
                if decoder.wait(timeout=30) != 0:
                    raise RuntimeError('Appearance decoder failed')
        finally:
            if decoder.poll() is None:
                decoder.terminate()
                try:
                    decoder.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    decoder.kill(); decoder.wait(timeout=3)
    if tiles:
        while len(tiles) % 6:
            tiles.append(np.zeros_like(tiles[0]))
        cv2.imwrite(str(temp/'shirt-review.jpg'), np.vstack([np.hstack(tiles[i:i+6]) for i in range(0, len(tiles), 6)]))
        (temp/'shirt-review.json').write_text(json.dumps(sample_records, indent=2)+'\n')
    subprocess.run([str(engine), '--tactics', str(block), str(output/'engine')], check=True, timeout=120)
    result = {'status': 'completed', 'wall_seconds': time.monotonic()-started,
              'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
              'source_movie_sha256': next(f['sha256'] for f in metrics['files'] if f['name'] == 'match-2015-2030.mp4'),
              'input_scene_sha256': digest(package/'scene.json'), 'input_actor_sha256': digest(package/'actors.jsonl.gz'),
              'observations_sha256': digest(block), 'engine_sha256': digest(engine), 'adapter_sha256': digest(Path(__file__)),
              'summary': json.loads((output/'engine/summary.json').read_text()),
              'photometry': 'Torso18..50%height in matched calibrated detector view,28..72%width,8x10samples; whiteV>145/S<65,darkV<115,exclude greenH32..100/S>35; no body-height assumption for shirt',
              'selected_source_indices': selected, 'process_io': Path('/proc/self/io').read_text(),
              'new_bytes': sum(p.stat().st_size for p in output.rglob('*') if p.is_file())}
    if result['new_bytes'] > 100_000_000:
        raise ValueError('New artifact budget exceeded')
    (output/'preparation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('selected_source_indices', 'process_io')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'output', 'engine', 'detections'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); cv2.setNumThreads(2)
    prepare(args.source, args.output, args.engine, args.detections)
