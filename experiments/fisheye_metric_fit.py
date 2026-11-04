#!/usr/bin/env python3
"""Fit lens and camera pose together, in pixels, against goal corners and pitch lines.

Only the goal size is imposed. Pitch size and camera position are fitted, and then compared
with the owner's approximate values as a check. Forward model: cv2.fisheye.projectPoints.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fisheye_calibrate as fc

NAMES = ['f', 'k1', 'rx', 'ry', 'rz', 'Cx', 'Cy', 'Cz', 'L', 'W', 'g']
SCALE = np.array([50, .1, .1, .1, .1, 3, 3, 1, 5, 3, 3], dtype=float)
LINE_WEIGHT_POINTS = 4


def corners(q, goal_width, goal_height):
    """World points: x along the pitch, y away from the near line, z up."""
    L, g = q[8], q[10]
    half = goal_width / 2
    return {'left-near-top': (0, g - half, goal_height), 'left-near-base': (0, g - half, 0),
            'left-far-top': (0, g + half, goal_height), 'left-far-base': (0, g + half, 0),
            'right-near-top': (L, g - half, goal_height), 'right-near-base': (L, g - half, 0),
            'right-far-top': (L, g + half, goal_height), 'right-far-base': (L, g + half, 0)}


def project(world, q, center):
    f, k1 = q[0], q[1]
    K = np.array([[f, 0, center[0]], [0, f, center[1]], [0, 0, 1]], dtype=float)
    R = cv2.Rodrigues(q[2:5])[0]
    t = -R @ q[5:8]
    points = np.asarray(world, dtype=float).reshape(-1, 1, 3)
    return cv2.fisheye.projectPoints(points, q[2:5].reshape(3, 1), t.reshape(3, 1), K, np.array([k1, 0, 0, 0.]))[0].reshape(-1, 2)


def line_residual(pixels, start, end, q, center):
    """Pixel-scaled distance of observed rays from the plane of a world line and the camera."""
    R = cv2.Rodrigues(q[2:5])[0]
    normal = R @ np.cross(np.asarray(end, float) - start, np.asarray(start, float) - q[5:8])
    normal /= np.linalg.norm(normal)
    params = (center[0], center[1], q[0], q[1], 0.)
    return q[0] * (fc.rays(pixels, params) @ normal) * np.sqrt(LINE_WEIGHT_POINTS / len(pixels))


def residuals(q, data, center, goal_width, goal_height, skip=()):
    model = corners(q, goal_width, goal_height)
    names = [name for name in data['corners'] if name not in skip]
    out = [(project([model[name] for name in names], q, center) - np.array([data['corners'][name] for name in names])).ravel()]
    L, W = q[8], q[9]
    out.append(line_residual(data['near-sideline'], (0, 0, 0), (L, 0, 0), q, center))
    out.append(line_residual(data['right-end-line'], (L, 0, 0), (L, W, 0), q, center))
    out.append(line_residual(data['far-grass-edge'], (0, W, 0), (L, W, 0), q, center))
    return np.concatenate(out)


def fit(q0, *args, iterations=120, skip=()):
    q = np.array(q0, dtype=float)
    current = residuals(q, *args, skip=skip)
    damping = 1e-2
    for _ in range(iterations):
        J = np.empty((len(current), len(q)))
        for index in range(len(q)):
            delta = np.zeros(len(q))
            delta[index] = SCALE[index] * 1e-4
            J[:, index] = (residuals(q + delta, *args, skip=skip) - current) / 1e-4
        A, b = J.T @ J, J.T @ current
        for _ in range(12):
            step = -np.linalg.solve(A + damping * np.diag(np.diag(A) + 1e-9), b) * SCALE
            trial = residuals(q + step, *args, skip=skip)
            if trial @ trial < current @ current:
                q, current = q + step, trial
                damping = max(damping / 3, 1e-9)
                break
            damping *= 4
        else:
            break
    return q, current


def observations(median, lines_path):
    gray = cv2.cvtColor(cv2.imread(str(median)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    named = {line['name']: fc.snap_line(gray, line) for line in json.loads(lines_path.read_text())['lines']}
    post = {'left-near': 'left-post-a', 'left-far': 'left-post-b', 'right-near': 'right-post-a', 'right-far': 'right-post-b'}
    points = {}
    for key, name in post.items():
        points[f'{key}-top'], points[f'{key}-base'] = named[name][0], named[name][-1]
    return {'corners': points, **{name: named[name] for name in ('near-sideline', 'right-end-line', 'far-grass-edge')}}


def initial(basis, f, k1, measures):
    right, down, forward = basis.T
    R = np.column_stack([right, forward, -down])
    L, W = measures['pitch_length_m'], measures['pitch_width_m']
    return np.array([f, k1, *cv2.Rodrigues(R)[0].ravel(), .45 * L, -.2, measures['camera_height_m'], L, W, W / 2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).with_name('configs')
    parser.add_argument('median', type=Path)
    parser.add_argument('--lines', type=Path, default=here / 'lens-lines-cancha3.json')
    parser.add_argument('--measures', type=Path, default=here / 'cancha3-measures.json')
    parser.add_argument('--lens', type=Path, default=here / 'lens-cancha3.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    measures = json.loads(args.measures.read_text())
    lens = json.loads(args.lens.read_text())
    center = (lens['params']['cx'], lens['params']['cy'])
    basis = np.array(lens['level_basis_columns'])
    data = observations(args.median, args.lines)
    size = (center, measures['goal_width_m'], measures['goal_height_m'])
    runs = []
    for f, k1 in ((369., 0.), (330., .05), (420., -.07), (300., .12)):
        q, residual = fit(initial(basis, f, k1, measures), data, *size)
        runs.append((float(residual @ residual), q))
    runs.sort(key=lambda run: run[0])
    best = runs[0][1]
    model = corners(best, measures['goal_width_m'], measures['goal_height_m'])
    corner_error = {name: float(np.linalg.norm(project([model[name]], best, center)[0] - data['corners'][name]))
                    for name in data['corners']}
    holdout = {}
    for group in ('left-near', 'left-far', 'right-near', 'right-far'):
        skip = (f'{group}-top', f'{group}-base')
        q, _ = fit(best, data, *size, skip=skip, iterations=60)
        held = corners(q, measures['goal_width_m'], measures['goal_height_m'])
        holdout[group] = {
            'fit': dict(zip(NAMES, np.round(q, 3).tolist())),
            'pixel_error': {name: float(np.linalg.norm(project([held[name]], q, center)[0] - data['corners'][name])) for name in skip}}
    report = {'status': 'approximate owner measures', 'params': dict(zip(NAMES, np.round(best, 4).tolist())),
              'center': center, 'start_costs': [round(run[0], 1) for run in runs], 'corner_pixel_error': corner_error,
              'holdout_post': holdout, 'measures': measures}
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('params', report['params'])
    print('start costs', report['start_costs'])
    print('corner px', {k: round(v, 1) for k, v in corner_error.items()})
    for group, item in holdout.items():
        print('holdout', group, {k: round(v, 1) for k, v in item['pixel_error'].items()},
              'f', item['fit']['f'], 'k1', item['fit']['k1'], 'L', item['fit']['L'], 'W', item['fit']['W'], 'Cz', item['fit']['Cz'])


if __name__ == '__main__':
    main()
