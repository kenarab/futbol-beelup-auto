#!/usr/bin/env python3
"""Bounded CPU zoom exercise: follow motion on a Pannini view, upscale after the crop.

A motion heuristic for a fixed camera: it detects no ball or player. A long pass only
registers as the zone of motion moving quickly across the pitch.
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
from wide_projection_review import focal_for, inverse_plane

CANVAS = (1280, 720)
HFOV, CY, D, SOURCE_FOCAL, SOURCE_CENTER = 138., 100., 1, 363., 512.
ANALYSIS_SCALE = 2
ZOOMED = (640, 360)
OUTPUT = (1280, 720)
OUTPUT_FPS = 25
MAX_SECONDS = 30
MIN_WIDTH = 480.
SPAN_GAIN = 1.5
LOOK_SECONDS = 1.5
SMOOTH_SECONDS = .7
PITCH_POLYGON = np.array([(0, 320), (270, 205), (1150, 95), (1280, 95), (1280, 720), (0, 720)], dtype=np.float32)
PLAYER_HEIGHT_AT_Y260 = 75.
PLAYER_HEIGHT_SLOPE = .32


def source_maps(frame_basis, x, y):
    """Map float canvas pixels to fisheye source pixels."""
    f = focal_for(CANVAS[0], HFOV, D)
    rays = inverse_plane((x - CANVAS[0] / 2) / f, (y - CY) / f, D) @ frame_basis.T
    radial = np.linalg.norm(rays[..., :2], axis=-1)
    theta = np.arctan2(radial, rays[..., 2])
    factor = np.divide(SOURCE_FOCAL * theta, radial, out=np.full_like(radial, SOURCE_FOCAL), where=radial > 1e-12)
    source = rays[..., :2] * factor[..., None] + SOURCE_CENTER
    return source[..., 0].astype('float32'), source[..., 1].astype('float32')


def viewport_maps(frame_basis, view, size):
    left, top, width = view
    height = width * size[1] / size[0]
    yy, xx = np.mgrid[:size[1], :size[0]]
    return source_maps(frame_basis, left + (xx + .5) * width / size[0] - .5, top + (yy + .5) * height / size[1] - .5)


def gaussian_smooth(values, sigma):
    radius = max(1, int(3 * sigma))
    kernel = np.exp(-.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    padded = np.pad(values, radius, mode='edge')
    return np.convolve(padded, kernel, mode='valid')


def camera_path(focus, fps):
    """Return (left, top, width) per frame; offline look-ahead widens before a long move."""
    focus = np.asarray(focus, dtype=float)
    look = max(1, int(LOOK_SECONDS * fps))
    span = np.empty(len(focus))
    for index in range(len(focus)):
        window = focus[max(0, index - look):index + look + 1]
        span[index] = max(np.ptp(window[:, 0]), np.ptp(window[:, 1]) * CANVAS[0] / CANVAS[1])
    width = np.clip(MIN_WIDTH + SPAN_GAIN * span, MIN_WIDTH, CANVAS[0])
    sigma = SMOOTH_SECONDS * fps
    width = np.clip(gaussian_smooth(width, sigma), MIN_WIDTH, CANVAS[0])
    center = np.stack([gaussian_smooth(focus[:, axis], sigma) for axis in (0, 1)], axis=1)
    height = width * CANVAS[1] / CANVAS[0]
    left = np.clip(center[:, 0] - width / 2, 0, CANVAS[0] - width)
    top = np.clip(center[:, 1] - height / 2, 0, CANVAS[1] - height)
    return np.stack([left, top, width], axis=1)


def pitch_mask(height, width):
    """Provisional pitch polygon read from one 2026-11-02 frame, on the analysis grid."""
    mask = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask, [(PITCH_POLYGON / ANALYSIS_SCALE).astype(np.int32)], 255)
    return mask


def apparent_size_weights(height):
    """Per-row weight so a near player counts like a far one, which looks smaller."""
    y = (np.arange(height, dtype=np.float32) + .5) * ANALYSIS_SCALE
    player_height = np.maximum(PLAYER_HEIGHT_AT_Y260 + PLAYER_HEIGHT_SLOPE * (y - 260), 30)
    return (PLAYER_HEIGHT_AT_Y260 / player_height)[:, None] ** 2


def read_frames(capture, start, end):
    capture.set(cv2.CAP_PROP_POS_MSEC, max(0, start) * 1000)
    while True:
        ok, image = capture.read()
        if not ok:
            return
        pts = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
        if pts < start:
            continue
        if pts >= end:
            return
        yield pts, image


def analyse(video, basis, start, duration, preroll):
    """Return per-frame PTS and the canvas position of the strongest recent motion."""
    width, height = CANVAS[0] // ANALYSIS_SCALE, CANVAS[1] // ANALYSIS_SCALE
    yy, xx = np.mgrid[:height, :width]
    mx, my = source_maps(basis, (xx + .5) * ANALYSIS_SCALE - .5, (yy + .5) * ANALYSIS_SCALE - .5)
    capture = cv2.VideoCapture(str(video))
    frames = [(pts, cv2.remap(image, mx, my, cv2.INTER_LINEAR))
              for pts, image in read_frames(capture, start - preroll, start)]
    if not frames:
        raise ValueError('No pre-roll frames')
    background = np.median(np.stack([f for _, f in frames[::max(1, len(frames) // 40)]]), axis=0).astype(np.uint8)
    mask = pitch_mask(height, width)
    weights = apparent_size_weights(height)
    model = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=25, detectShadows=False)
    for _, image in frames:
        model.apply(image)
    heat = np.zeros((height, width), np.float32)
    decay = .92
    previous = cv2.cvtColor(frames[-1][1], cv2.COLOR_BGR2GRAY)
    times, focus = [], []
    for pts, image in read_frames(capture, start, start + duration):
        small = cv2.remap(image, mx, my, cv2.INTER_LINEAR)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        foreground = cv2.medianBlur(model.apply(small), 3)
        moving = cv2.bitwise_and(foreground, cv2.inRange(cv2.absdiff(gray, previous), 12, 255))
        moving = cv2.bitwise_and(moving, mask)
        previous = gray
        heat = heat * decay + cv2.GaussianBlur((moving > 0).astype(np.float32) * weights, (0, 0), 28)
        y, x = np.unravel_index(int(np.argmax(heat)), heat.shape)
        times.append(pts)
        focus.append(((x + .5) * ANALYSIS_SCALE, (y + .5) * ANALYSIS_SCALE))
    capture.release()
    return np.array(times), np.array(focus), background, mask


def debug_image(background, mask, focus, path):
    image = cv2.resize(background, CANVAS)
    outline = cv2.resize(mask, CANVAS, interpolation=cv2.INTER_NEAREST)
    contours, _ = cv2.findContours(outline, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(image, contours, -1, (0, 255, 255), 2)
    points = focus.astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(image, [points], False, (0, 0, 255), 2)
    cv2.imwrite(str(path), image)


def render(video, basis, start, duration, times, views, out_dir, audio=True):
    def encoder(path):
        command = ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{OUTPUT[0]}x{OUTPUT[1]}',
                   '-r', str(OUTPUT_FPS), '-i', '-', '-ss', str(start), '-t', str(duration), '-i', str(video),
                   '-map', '0:v:0', '-map', '1:a:0?', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
                   '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-threads', '4', str(path)]
        return subprocess.Popen(command, stdin=subprocess.PIPE)

    zoom = encoder(out_dir / 'zoom-lanczos.mp4')
    wide = encoder(out_dir / 'wide-reference.mp4')
    wx, wy = viewport_maps(basis, (0., 0., float(CANVAS[0])), OUTPUT)
    capture = cv2.VideoCapture(str(video))
    frames = read_frames(capture, start, start + duration)
    current = next(frames)
    upcoming = next(frames, None)
    records = []
    for index in range(int(round(duration * OUTPUT_FPS))):
        target = start + index / OUTPUT_FPS
        while upcoming is not None and upcoming[0] <= target:
            current, upcoming = upcoming, next(frames, None)
        pts, image = current
        view = views[int(np.argmin(np.abs(times - pts)))]
        mx, my = viewport_maps(basis, tuple(view), ZOOMED)
        crop = cv2.remap(image, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        zoom.stdin.write(cv2.resize(crop, OUTPUT, interpolation=cv2.INTER_LANCZOS4).tobytes())
        wide.stdin.write(cv2.remap(image, wx, wy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes())
        records.append({'output_frame': index, 'source_pts': round(pts, 3), 'left': round(float(view[0]), 1),
                        'top': round(float(view[1]), 1), 'width': round(float(view[2]), 1)})
    capture.release()
    for encoder_process in (zoom, wide):
        encoder_process.stdin.close()
        if encoder_process.wait():
            raise RuntimeError('ffmpeg failed')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--start', type=float, required=True)
    parser.add_argument('--duration', type=float, default=MAX_SECONDS)
    parser.add_argument('--preroll', type=float, default=20)
    parser.add_argument('--geometry', type=Path, default=Path(__file__).with_name('configs') / 'pannini-roi-order-20261025.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not 0 < args.duration <= MAX_SECONDS:
        raise SystemExit(f'--duration must be at most {MAX_SECONDS} s')
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / 'camera-path.json').exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    cv2.setNumThreads(4)
    basis = np.array(json.loads(args.geometry.read_text())['basis_columns'])
    times, focus, background, mask = analyse(args.video, basis, args.start, args.duration, args.preroll)
    fps = (len(times) - 1) / (times[-1] - times[0])
    views = camera_path(focus, fps)
    debug_image(background, mask, focus, args.output / 'motion-debug.png')
    records = render(args.video, basis, args.start, args.duration, times, views, args.output)
    (args.output / 'camera-path.json').write_text(json.dumps({
        'status': 'motion_heuristic_unreviewed', 'source': args.video.name, 'start': args.start,
        'duration': args.duration, 'geometry': str(args.geometry), 'source_fps_measured': round(fps, 3),
        'canvas': CANVAS, 'zoom_render': ZOOMED, 'output': OUTPUT, 'upscale_after_crop': 'cv2 Lanczos4',
        'min_width': MIN_WIDTH, 'frames': records}, indent=1) + '\n')
    widths = [r['width'] for r in records]
    print(f'{len(records)} frames, source {fps:.2f} fps, width {min(widths):.0f}-{max(widths):.0f} of {CANVAS[0]}')


if __name__ == '__main__':
    main()
