#!/usr/bin/env python3
"""CPU pipeline stage: sample a whole match and record moving blobs on the pitch.

Writes one JSON line per sampled frame: source seconds and each blob's feet in pitch metres,
area, width and mean shirt brightness. Blobs come from background subtraction, not detection.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fisheye_metric_fit as fm
import iso_view

SIZE = 1024
MIN_AREA = 25


def load_scene(fit_path, median_path):
    report = json.loads(Path(fit_path).read_text())
    params = report['variants'][report['selected']]['params']
    q = np.array([params[name] for name in fm.NAMES])
    return iso_view.Scene(q, tuple(report['center']), cv2.imread(str(median_path)))


def frame_blobs(scene, frame):
    """Blobs in pitch metres, with brightness taken from the upper part of each blob."""
    mask = iso_view.foreground(frame, scene.median)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blobs = []
    for label in range(1, count):
        area = int(stats[label, cv2.CC_STAT_AREA])
        if area < MIN_AREA:
            continue
        ys, xs = np.where(labels == label)
        ground = scene.ground_points(np.stack([xs, ys], axis=1))
        if len(ground) < 10:
            continue
        foot, width = iso_view.foot_and_width(ground, scene.C)
        if not scene.in_pitch(foot):
            continue
        # Far from the camera in the fisheye means up the body; use the half away from the feet.
        distance = np.hypot(ground[:, 0] - foot[0], ground[:, 1] - foot[1])
        upper = distance >= np.median(distance)
        below = np.flatnonzero(fm_below(scene, xs, ys))
        brightness = float(gray[ys[below][upper], xs[below][upper]].mean()) if upper.any() else float(gray[ys, xs].mean())
        blobs.append({'x': round(float(foot[0]), 2), 'y': round(float(foot[1]), 2), 'a': area,
                      'w': round(width, 2), 'b': round(brightness, 1)})
    return blobs


def fm_below(scene, xs, ys):
    """Same selection as Scene.ground_points, to index pixels alongside its result."""
    rays = iso_view.fc.rays(np.stack([xs, ys], axis=1).astype(float), scene.params) @ scene.R
    return rays[:, 2] < -.03


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--median', type=Path, required=True)
    parser.add_argument('--fit', type=Path, required=True)
    parser.add_argument('--fps', type=float, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    cv2.setNumThreads(2)
    scene = load_scene(args.fit, args.median)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix('.partial')
    decoder = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(args.video), '-map', '0:v:0', '-vf', f'fps={args.fps}',
                                '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    index = 0
    with temporary.open('w') as stream:
        while True:
            raw = decoder.stdout.read(SIZE * SIZE * 3)
            if len(raw) < SIZE * SIZE * 3:
                break
            frame = np.frombuffer(raw, np.uint8).reshape(SIZE, SIZE, 3)
            stream.write(json.dumps({'t': round(index / args.fps, 2), 'blobs': frame_blobs(scene, frame)}) + '\n')
            index += 1
    if decoder.wait():
        raise RuntimeError('ffmpeg failed')
    temporary.rename(args.output)
    print(f'{index} samples -> {args.output}')


if __name__ == '__main__':
    main()
