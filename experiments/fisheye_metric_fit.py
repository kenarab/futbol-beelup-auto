#!/usr/bin/env python3
"""Fit lens and camera pose together, in pixels, against goals, painted marks and lines.

The marks are the center spot and the two penalty marks: mid-length, mirrored about it, and
on the goals' axis. The penalty distance is fitted, not imposed. Variants differ in what the
owner's approximate measures fix. Forward model: cv2.fisheye.projectPoints.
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

NAMES = ['f', 'k1', 'rx', 'ry', 'rz', 'Cx', 'Cy', 'Cz', 'L', 'W', 'g', 'p', 'goal_w', 'goal_h']
SCALE = np.array([50, .1, .1, .1, .1, 3, 3, 1, 5, 3, 3, 2, .5, .5], dtype=float)
LINE_WEIGHT_POINTS = 4
POSTS = 'left-near', 'left-far', 'right-near', 'right-far'
MARKS = 'left-mark', 'center-mark', 'right-mark'
# Worst and mean held-out post error of the fit without marks, audit 2026-11-04.
PRIOR_HOLDOUT_PX = {'worst': 20.6, 'mean': 13.4}


def world_points(q):
    """World points: x along the pitch, y away from the near line, z up."""
    L, g, p, width, height = q[8], q[10], q[11], q[12], q[13]
    points = {'left-mark': (p, g, 0), 'center-mark': (L / 2, g, 0), 'right-mark': (L - p, g, 0)}
    for side, x in (('left', 0), ('right', L)):
        for end, y in (('near', g - width / 2), ('far', g + width / 2)):
            points[f'{side}-{end}-top'] = (x, y, height)
            points[f'{side}-{end}-base'] = (x, y, 0)
    return points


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


def residuals(q, data, center, skip=()):
    model = world_points(q)
    names = [name for name in data['points'] if name not in skip]
    out = [(project([model[name] for name in names], q, center) - np.array([data['points'][name] for name in names])).ravel()]
    L, W = q[8], q[9]
    out.append(line_residual(data['near-sideline'], (0, 0, 0), (L, 0, 0), q, center))
    out.append(line_residual(data['right-end-line'], (L, 0, 0), (L, W, 0), q, center))
    out.append(line_residual(data['far-grass-edge'], (0, W, 0), (L, W, 0), q, center))
    return np.concatenate(out)


def fit(q0, free, data, center, skip=(), iterations=120):
    """Levenberg-Marquardt over the free parameter indices."""
    q = np.array(q0, dtype=float)
    free = list(free)
    scale = SCALE[free]
    current = residuals(q, data, center, skip)
    damping = 1e-2
    for _ in range(iterations):
        J = np.empty((len(current), len(free)))
        for column, index in enumerate(free):
            trial = q.copy()
            trial[index] += SCALE[index] * 1e-4
            J[:, column] = (residuals(trial, data, center, skip) - current) / 1e-4
        A, b = J.T @ J, J.T @ current
        for _ in range(12):
            candidate = q.copy()
            candidate[free] += -np.linalg.solve(A + damping * np.diag(np.diag(A) + 1e-9), b) * scale
            trial = residuals(candidate, data, center, skip)
            if trial @ trial < current @ current:
                q, current = candidate, trial
                damping = max(damping / 3, 1e-9)
                break
            damping *= 4
        else:
            break
    return q, current


def mark_centroid(gray, seed, window):
    """Brightness centroid of a painted mark around a seed."""
    x, y = seed
    patch = gray[y - window:y + window, x - window:x + window]
    weight = np.clip(patch - np.median(patch) - 15, 0, None)
    if weight.sum() <= 0:
        raise ValueError(f'No mark near {seed}')
    ys, xs = np.mgrid[y - window:y + window, x - window:x + window]
    return np.array([(xs * weight).sum(), (ys * weight).sum()]) / weight.sum()


def observations(median, lines_path):
    gray = cv2.cvtColor(cv2.imread(str(median)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    config = json.loads(lines_path.read_text())
    named = {line['name']: fc.snap_line(gray, line) for line in config['lines']}
    post = {'left-near': 'left-post-a', 'left-far': 'left-post-b', 'right-near': 'right-post-a', 'right-far': 'right-post-b'}
    points = {}
    for key, name in post.items():
        points[f'{key}-top'], points[f'{key}-base'] = named[name][0], named[name][-1]
    for mark in config['marks']:
        points[mark['name']] = mark_centroid(gray, mark['seed'], mark['window'])
    return {'points': points, **{name: named[name] for name in ('near-sideline', 'right-end-line', 'far-grass-edge')}}


def initial(basis, measures):
    right, down, forward = basis.T
    R = np.column_stack([right, forward, -down])
    L, W = measures['pitch_length_m'], measures['pitch_width_m']
    return np.array([400., -.05, *cv2.Rodrigues(R)[0].ravel(), .5 * L, -.2, measures['camera_height_m'], L, W, W / 2, 5.,
                     measures['goal_width_m'], measures['goal_height_m']])


def point_errors(q, data, center, names):
    model = world_points(q)
    return {name: float(np.linalg.norm(project([model[name]], q, center)[0] - data['points'][name])) for name in names}


def holdout(q, free, data, center):
    """Refit without each post or mark, then measure the error on what was left out."""
    posts, marks = {}, {}
    for group in POSTS:
        skip = (f'{group}-top', f'{group}-base')
        refit, _ = fit(q, free, data, center, skip, iterations=60)
        posts.update(point_errors(refit, data, center, skip))
    for name in MARKS:
        refit, _ = fit(q, free, data, center, (name,), iterations=60)
        marks.update(point_errors(refit, data, center, (name,)))
    return posts, marks


def line_rms(q, center, data):
    params = (center[0], center[1], q[0], q[1], 0.)
    return {name: fc.rms_degrees(fc.line_residuals(data[name], params))
            for name in ('near-sideline', 'right-end-line', 'far-grass-edge')}


def lens_config(q, center, lens):
    R = cv2.Rodrigues(q[2:5])[0]
    right, forward, down = R[:, 0], R[:, 1], -R[:, 2]
    basis = np.column_stack([right, down, forward])
    view = fc.view_basis(basis, fc.rays(np.array([fc.PITCH_CENTER_PIXEL]), (center[0], center[1], q[0], q[1], 0.))[0])
    return {**lens,
            'status': 'provisional: fitted to goals, painted marks and lines with approximate owner measures',
            'params': {'cx': center[0], 'cy': center[1], 'f': round(float(q[0]), 5), 'k1': round(float(q[1]), 5), 'k2': 0.0},
            'level_basis_columns': basis.tolist(), 'view_basis_columns': view.tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).with_name('configs')
    parser.add_argument('median', type=Path)
    parser.add_argument('--lines', type=Path, default=here / 'lens-lines-cancha3.json')
    parser.add_argument('--measures', type=Path, default=here / 'cancha3-measures.json')
    parser.add_argument('--lens', type=Path, default=here / 'lens-cancha3.json')
    parser.add_argument('--adopt', action='store_true', help='Replace the lens config if the held-out rule passes')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    measures = json.loads(args.measures.read_text())
    lens = json.loads(args.lens.read_text())
    center = (lens['params']['cx'], lens['params']['cy'])
    data = observations(args.median, args.lines)
    start = initial(np.array(lens['level_basis_columns']), measures)
    pose = list(range(12))
    variants = {
        'goal fixed, height free': pose,
        'goal fixed, height 4 m': [i for i in pose if i != 7],
        'goal free, height 4 m': [i for i in range(14) if i != 7],
    }
    report = {}
    for name, free in variants.items():
        q, residual = fit(start, free, data, center)
        posts, marks = holdout(q, free, data, center)
        report[name] = {
            'params': dict(zip(NAMES, np.round(q, 4).tolist())), 'cost': float(residual @ residual),
            'point_error_px': point_errors(q, data, center, data['points']), 'holdout_posts_px': posts,
            'holdout_marks_px': marks, 'line_rms_degrees': line_rms(q, center, data),
            'worst_post_px': max(posts.values()), 'mean_post_px': float(np.mean(list(posts.values())))}
        item = report[name]
        print(f"{name}: cost {item['cost']:.1f} | posts held out worst {item['worst_post_px']:.1f} mean {item['mean_post_px']:.1f}"
              f" | marks held out {[round(v, 1) for v in marks.values()]} | lines deg {[round(v, 3) for v in item['line_rms_degrees'].values()]}")
        print('   ', {k: round(v, 2) for k, v in item['params'].items() if k not in ('rx', 'ry', 'rz')},
              f"camera at {100 * q[5] / q[8]:.0f}% from left")
    # A free goal lowers the error but reached a 1.25 m goal height, so it only informs.
    eligible = [name for name in report if name.startswith('goal fixed')]
    best = min(eligible, key=lambda name: report[name]['mean_post_px'])
    passed = report[best]['worst_post_px'] < PRIOR_HOLDOUT_PX['worst'] and report[best]['mean_post_px'] < PRIOR_HOLDOUT_PX['mean']
    summary = {'selected': best, 'prior_holdout_px': PRIOR_HOLDOUT_PX, 'rule_passed': passed, 'center': center, 'variants': report}
    args.output.write_text(json.dumps(summary, indent=2) + '\n')
    print('selected', best, 'rule passed', passed)
    if args.adopt and passed:
        q = np.array([report[best]['params'][name] for name in NAMES])
        args.lens.write_text(json.dumps(lens_config(q, center, lens), indent=2) + '\n')
        print('lens replaced')


if __name__ == '__main__':
    main()
