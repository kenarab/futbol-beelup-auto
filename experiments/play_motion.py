#!/usr/bin/env python3
"""CPU stage for HL-003: per-sample motion inside this pitch and its goal mouths.

Zones are polygons in 960x540 coordinates, drawn for the EL POLI Cancha 7 corner
camera (1920x1080). Motion is a frame difference, not detection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT = 480, 270
RATE = 2.0
THRESHOLD = 18
# 960x540 reference coordinates.
ZONES = {
    'pitch': [(95, 88), (445, 66), (950, 238), (950, 540), (232, 540)],
    'near_goal': [(770, 250), (955, 250), (955, 490), (800, 490), (740, 360)],
    'far_goal': [(170, 42), (285, 38), (295, 118), (175, 125)],
}


def masks(width=WIDTH, height=HEIGHT):
    out = {}
    scale = width / 960
    for name, poly in ZONES.items():
        mask = np.zeros((height, width), np.uint8)
        cv2.fillPoly(mask, [np.round(np.array(poly) * scale).astype(np.int32)], 1)
        out[name] = mask.astype(bool)
    return out


def frames(video: Path):
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-threads', '4', '-i', str(video),
               '-vf', f'fps={RATE},scale={WIDTH}:{HEIGHT}:flags=area,format=gray',
               '-f', 'rawvideo', '-']
    with subprocess.Popen(command, stdout=subprocess.PIPE, bufsize=WIDTH * HEIGHT * 64) as proc:
        size = WIDTH * HEIGHT
        while (raw := proc.stdout.read(size)) and len(raw) == size:
            yield np.frombuffer(raw, np.uint8).reshape(HEIGHT, WIDTH)
        if proc.wait():
            raise RuntimeError(f'ffmpeg exit {proc.returncode}')


def motion_fractions(previous: np.ndarray, current: np.ndarray, zone_masks: dict) -> dict:
    a = cv2.GaussianBlur(previous, (5, 5), 0)
    b = cv2.GaussianBlur(current, (5, 5), 0)
    moving = cv2.absdiff(a, b) > THRESHOLD
    return {name: round(float(moving[m].mean()), 5) for name, m in zone_masks.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--overlay', type=Path, help='optional JPEG of the zones on a frame')
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    start = time.monotonic()
    zone_masks = masks()
    samples, previous = [], None
    for index, frame in enumerate(frames(args.video)):
        if previous is not None:
            samples.append({'t': round(index / RATE, 2), **motion_fractions(previous, frame, zone_masks)})
        elif args.overlay:
            view = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            for name, poly in ZONES.items():
                pts = np.round(np.array(poly) * WIDTH / 960).astype(np.int32)
                cv2.polylines(view, [pts], True, (0, 255, 255) if name == 'pitch' else (0, 0, 255), 1)
            cv2.imwrite(str(args.overlay), view)
        previous = frame
    digest = hashlib.sha256()
    with args.video.open('rb') as stream:
        while chunk := stream.read(1 << 22):
            digest.update(chunk)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        'status': 'unverified_signal', 'source': args.video.name, 'source_sha256': digest.hexdigest(),
        'method': {'rate_hz': RATE, 'size': [WIDTH, HEIGHT], 'threshold': THRESHOLD,
                   'zones_960x540': ZONES, 'blur': 5},
        'elapsed_seconds': round(time.monotonic() - start, 2), 'samples': samples}) + '\n')
    print(f'{len(samples)} samples in {time.monotonic() - start:.1f}s -> {args.output}')


if __name__ == '__main__':
    main()
