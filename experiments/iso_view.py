#!/usr/bin/env python3
"""Bounded CPU exercise: a view without perspective, from the fixed camera.

The empty pitch comes from a median frame projected onto the ground, drawn axonometrically.
Each moving blob becomes an upright card at its feet, sampled from the source through the
fitted pose, so every player keeps the same scale. Blobs come from background subtraction;
there is no player or ball detection and no tracking.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fisheye_calibrate as fc
import fisheye_metric_fit as fm

PIXELS_PER_M = 40.
PAD_M = .8
ELEVATION = math.radians(38)
CARD_HEIGHT_M = 2.3
HEADROOM_M = 2.6
MIN_CARD_AREA = 25
MIN_BALL_AREA = 3
MAX_SECONDS = 30
BACKGROUND = (30, 34, 30)


class Scene:
    def __init__(self, q, center, median):
        self.q, self.center, self.median = q, center, median
        self.L, self.W, self.C = q[8], q[9], q[5:8]
        self.R = cv2.Rodrigues(q[2:5])[0]
        self.params = (center[0], center[1], q[0], q[1], 0.)
        self.width = int((self.L + 2 * PAD_M) * PIXELS_PER_M) // 2 * 2
        depth = (self.W + 2 * PAD_M) * PIXELS_PER_M * math.sin(ELEVATION)
        self.height = int(depth + HEADROOM_M * PIXELS_PER_M) // 2 * 2
        v, u = np.mgrid[:self.height, :self.width]
        X = u / PIXELS_PER_M - PAD_M
        Y = (self.height - v) / PIXELS_PER_M / math.sin(ELEVATION) - PAD_M
        ground = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], axis=1)
        maps = fm.project(ground, q, center).reshape(*X.shape, 2).astype(np.float32)
        self.map_x, self.map_y = maps[..., 0], maps[..., 1]
        self.outside = (X < -PAD_M / 2) | (X > self.L + PAD_M / 2) | (Y < -PAD_M / 2) | (Y > self.W + PAD_M / 2)
        self.pitch = cv2.remap(median, self.map_x, self.map_y, cv2.INTER_LINEAR)
        self.pitch[self.outside] = BACKGROUND
        self.draw_goals(self.pitch)

    def to_output(self, x, y, z=0.):
        """Axonometric projection: pitch axes stay parallel and heights keep one scale."""
        return (int(round((x + PAD_M) * PIXELS_PER_M)),
                int(round(self.height - (y + PAD_M) * PIXELS_PER_M * math.sin(ELEVATION) - z * PIXELS_PER_M)))

    def draw_goals(self, canvas):
        g, half, top = self.q[10], self.q[12] / 2, self.q[13]
        for x in (0., self.L):
            near, far = g - half, g + half
            for a, b in (((x, near, 0), (x, near, top)), ((x, far, 0), (x, far, top)), ((x, near, top), (x, far, top))):
                cv2.line(canvas, self.to_output(*a), self.to_output(*b), (235, 235, 235), 2, cv2.LINE_AA)

    def ground_points(self, pixels):
        rays = fc.rays(np.asarray(pixels, dtype=float), self.params) @ self.R
        below = rays[:, 2] < -.03
        return self.C + rays[below] * (self.C[2] / -rays[below, 2:3])

    def in_pitch(self, foot):
        return -.5 < foot[0] < self.L + .5 and -.5 < foot[1] < self.W + .5


def foreground(frame, median):
    """Pixels that differ from the empty pitch, without shadows of unchanged hue."""
    difference = cv2.absdiff(frame, median).max(axis=2)
    ratio = (cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) + 1) / (cv2.cvtColor(median, cv2.COLOR_BGR2GRAY).astype(np.float32) + 1)
    hue = np.abs(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)[..., 0].astype(np.int16) - cv2.cvtColor(median, cv2.COLOR_BGR2HSV)[..., 0].astype(np.int16))
    shadow = (ratio > .35) & (ratio < .95) & (hue < 12)
    mask = ((difference > 28) & ~shadow).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))


def foot_and_width(ground, camera):
    """Feet are the ground point nearest the camera: a body projects outward from them."""
    offset = ground[:, :2] - camera[:2]
    distance = np.hypot(offset[:, 0], offset[:, 1])
    foot = ground[int(np.argmin(distance))]
    longitude = np.arctan2(offset[:, 0], offset[:, 1])
    spread = np.ptp(np.percentile(longitude, [3, 97]))
    return foot, float(np.clip(spread * max(distance.min(), .5) + .5, .8, 4.))


def draw_card(scene, canvas, frame, mask, foot, width):
    away = foot[:2] - scene.C[:2]
    away = away / np.linalg.norm(away)
    side = np.array([away[1], -away[0]])
    columns, rows = int(width * PIXELS_PER_M), int(CARD_HEIGHT_M * PIXELS_PER_M)
    across, up = np.meshgrid(np.linspace(-width / 2, width / 2, columns), np.linspace(CARD_HEIGHT_M, 0, rows))
    world = np.stack([foot[0] + side[0] * across, foot[1] + side[1] * across, up], axis=-1).reshape(-1, 3)
    source = fm.project(world, scene.q, scene.center).reshape(rows, columns, 2).astype(np.float32)
    texture = cv2.remap(frame, source[..., 0], source[..., 1], cv2.INTER_CUBIC)
    alpha = cv2.GaussianBlur(cv2.remap(mask, source[..., 0], source[..., 1], cv2.INTER_LINEAR).astype(np.float32) / 255, (0, 0), .8)[..., None]
    x, y = scene.to_output(foot[0], foot[1])
    left, top = x - columns // 2, y - rows
    x0, y0, x1, y1 = max(left, 0), max(top, 0), min(left + columns, scene.width), min(top + rows, scene.height)
    if x1 <= x0 or y1 <= y0:
        return
    a = alpha[y0 - top:y1 - top, x0 - left:x1 - left]
    canvas[y0:y1, x0:x1] = (a * texture[y0 - top:y1 - top, x0 - left:x1 - left] + (1 - a) * canvas[y0:y1, x0:x1]).astype(np.uint8)


def render_frame(scene, frame):
    mask = foreground(frame, scene.median)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    canvas = scene.pitch.copy()
    small = np.zeros(mask.shape, np.uint8)
    cards = []
    for label in range(1, count):
        area = stats[label, cv2.CC_STAT_AREA]
        if area < MIN_BALL_AREA:
            continue
        if area < MIN_CARD_AREA:
            small[labels == label] = 255
            continue
        ys, xs = np.where(labels == label)
        ground = scene.ground_points(np.stack([xs, ys], axis=1))
        if len(ground) < 10:
            continue
        foot, width = foot_and_width(ground, scene.C)
        if scene.in_pitch(foot):
            cards.append((foot, width))
    # Small blobs such as the ball are drawn flat, so a ball in the air lands in the wrong place.
    flat = cv2.remap(small, scene.map_x, scene.map_y, cv2.INTER_LINEAR) > 40
    flat &= ~scene.outside
    canvas[flat] = cv2.remap(frame, scene.map_x, scene.map_y, cv2.INTER_LINEAR)[flat]
    for foot, width in sorted(cards, key=lambda card: -card[0][1]):
        draw_card(scene, canvas, frame, mask, foot, width)
    return canvas, len(cards)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--median', type=Path, required=True)
    parser.add_argument('--fit', type=Path, required=True)
    parser.add_argument('--start', type=float, required=True)
    parser.add_argument('--duration', type=float, default=MAX_SECONDS)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not 0 < args.duration <= MAX_SECONDS:
        raise SystemExit(f'--duration must be at most {MAX_SECONDS} s')
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    report = json.loads(args.fit.read_text())
    params = report['variants'][report['selected']]['params']
    q = np.array([params[name] for name in fm.NAMES])
    cv2.setNumThreads(4)
    scene = Scene(q, tuple(report['center']), cv2.imread(str(args.median)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoder = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{scene.width}x{scene.height}', '-r', '25', '-i', '-',
         '-ss', str(args.start), '-t', str(args.duration), '-i', str(args.video), '-map', '0:v:0', '-map', '1:a:0?',
         '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-threads', '4', str(args.output)],
        stdin=subprocess.PIPE)
    capture = cv2.VideoCapture(str(args.video))
    capture.set(cv2.CAP_PROP_POS_MSEC, args.start * 1000)
    frames, cards = 0, []
    while frames < int(round(args.duration * 25)):
        ok, frame = capture.read()
        if not ok:
            break
        canvas, count = render_frame(scene, frame)
        encoder.stdin.write(canvas.tobytes())
        frames, cards = frames + 1, cards + [count]
    capture.release()
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError('ffmpeg failed')
    print(f'{frames} frames, {scene.width}x{scene.height}, cards per frame median {int(np.median(cards))} min {min(cards)} max {max(cards)}')


if __name__ == '__main__':
    main()
