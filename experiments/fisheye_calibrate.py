#!/usr/bin/env python3
"""Fit an OpenCV fisheye (Kannala-Brandt) lens from lines straight in 3D.

Rays to a straight 3D line lie in one plane through the camera, so each line's residual
is the rays' distance from their best-fit plane. OpenCV supplies the camera model through
cv2.fisheye.undistortPoints; it has no line-based calibrator, so the optimizer is local.
Leave-one-line-out residuals measure lines that did not take part in the fit.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

LONG_LINES = 'near-sideline', 'left-box-front', 'right-box-front', 'right-end-line', 'far-grass-edge'
INITIAL = (512., 512., 363., 0., 0.)
PITCH_CENTER_PIXEL = (510., 400.)


def resample(seeds, step):
    seeds = np.asarray(seeds, dtype=float)
    lengths = np.linalg.norm(np.diff(seeds, axis=0), axis=1)
    distance = np.concatenate([[0], np.cumsum(lengths)])
    samples = np.arange(0, distance[-1] + 1e-6, step)
    return np.stack([np.interp(samples, distance, seeds[:, axis]) for axis in (0, 1)], axis=1)


def snap_line(gray, line, step=4.):
    """Move each seeded sample along the line normal to the ridge or strongest edge."""
    points = resample(line['seeds'], step)
    tangent = np.gradient(points, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    offsets = np.arange(-line['search'], line['search'] + .25, .5, dtype=np.float32)
    snapped = []
    for point, direction in zip(points, normal):
        ray = (point[None] + offsets[:, None] * direction).astype(np.float32)
        profile = cv2.remap(gray, ray[:, 0][None], ray[:, 1][None], cv2.INTER_LINEAR)[0].astype(float)
        if line['snap'] == 'edge':
            score = np.abs(np.gradient(cv2.GaussianBlur(profile[None], (0, 0), 1.5)[0]))
        else:
            score = np.clip(profile - np.percentile(profile, 30), 0, None)
        if score.sum() <= 0:
            continue
        snapped.append(point + direction * (offsets * score ** 2).sum() / (score ** 2).sum())
    return np.array(snapped)


def rays(points, params):
    cx, cy, f, k1, k2 = params
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], dtype=float)
    D = np.array([k1, k2, 0, 0], dtype=float)
    plane = cv2.fisheye.undistortPoints(points.reshape(-1, 1, 2).astype(np.float64), K, D).reshape(-1, 2)
    ray = np.concatenate([plane, np.ones((len(plane), 1))], axis=1)
    return ray / np.linalg.norm(ray, axis=1, keepdims=True)


def plane_normal(unit_rays):
    return np.linalg.svd(unit_rays, full_matrices=False)[2][-1]


def line_residuals(points, params):
    unit = rays(points, params)
    return unit @ plane_normal(unit)


def all_residuals(lines, free, base, values):
    params = np.array(base, dtype=float)
    params[free] = values
    return np.concatenate([line_residuals(points, params) for points in lines])


def fit(lines, free=(0, 1, 2, 3, 4), base=INITIAL, iterations=60):
    """Levenberg-Marquardt with a numeric Jacobian, over the free parameter indices."""
    free = list(free)
    values = np.array(base, dtype=float)[free]
    scale = np.array([50., 50., 50., .1, .05, ])[free]
    damping = 1e-3
    current = all_residuals(lines, free, base, values)
    for _ in range(iterations):
        jacobian = np.empty((len(current), len(free)))
        for index in range(len(free)):
            delta = np.zeros(len(free))
            delta[index] = scale[index] * 1e-4
            jacobian[:, index] = (all_residuals(lines, free, base, values + delta) - current) / (scale[index] * 1e-4)
        scaled = jacobian * scale
        system, gradient = scaled.T @ scaled, scaled.T @ current
        improved = False
        for _ in range(12):
            step = -np.linalg.solve(system + damping * np.diag(np.diag(system) + 1e-12), gradient) * scale
            trial = all_residuals(lines, free, base, values + step)
            if trial @ trial < current @ current:
                values, current, improved = values + step, trial, True
                damping = max(damping / 3, 1e-9)
                break
            damping *= 4
        if not improved or np.abs(step / scale).max() < 1e-7:
            break
    params = np.array(base, dtype=float)
    params[free] = values
    return params


def rms_degrees(residuals):
    return float(np.degrees(np.arcsin(np.sqrt(np.mean(np.square(residuals))))))


def leave_one_out(named, free, base=INITIAL):
    """Residual of each long line under parameters fitted without that line."""
    report = {}
    for name in LONG_LINES:
        params = fit([points for other, points in named.items() if other != name], free, base)
        report[name] = {'rms_degrees': rms_degrees(line_residuals(named[name], params)),
                        'params': [round(float(v), 5) for v in params]}
    return report


def image_circle(image, threshold=18):
    """Least-squares circle through the boundary of the lit image disc."""
    gray = cv2.GaussianBlur(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (0, 0), 2)
    mask = (gray > threshold).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    disc = (labels == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    contour = max(cv2.findContours(disc, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len).reshape(-1, 2).astype(float)
    inner = contour[(contour.min(axis=1) > 3) & (contour.max(axis=1) < image.shape[0] - 4)]
    A = np.column_stack([2 * inner, np.ones(len(inner))])
    solution = np.linalg.lstsq(A, (inner ** 2).sum(axis=1), rcond=None)[0]
    return {'cx': float(solution[0]), 'cy': float(solution[1]),
            'radius': float(np.sqrt(solution[2] + solution[0] ** 2 + solution[1] ** 2)), 'boundary_points': len(inner)}


def gravity_basis(named, params):
    """Columns right, down, horizontal forward, from goalposts and the near sideline."""
    normals = [plane_normal(rays(points, params)) for name, points in named.items() if 'post' in name]
    down = np.linalg.svd(np.array(normals), full_matrices=False)[2][-1]
    if down[2] < 0:  # the camera looks down, so down has a positive optical-axis part
        down = -down
    right = np.cross(plane_normal(rays(named['near-sideline'], params)), down)
    right /= np.linalg.norm(right)
    if right[0] < 0:
        right = -right
    forward = np.cross(right, down)
    return np.column_stack([right, down, forward])


def view_coordinates(unit_rays, basis, projection):
    """Rays to view-plane coordinates; rectilinear keeps every 3D line straight."""
    view = unit_rays @ basis
    if projection == 'rectilinear':
        return view[:, :2] / view[:, 2:3]
    longitude = np.arctan2(view[:, 0], view[:, 2])
    scale = 2 / (1 + np.cos(longitude))
    return np.column_stack([scale * np.sin(longitude), scale * view[:, 1] / np.hypot(view[:, 0], view[:, 2])])


def straightness_percent(points):
    """Largest deviation from the best-fit 2D line, as a percent of the segment length."""
    center = points - points.mean(axis=0)
    _, _, vt = np.linalg.svd(center, full_matrices=False)
    along, across = center @ vt[0], center @ vt[1]
    return float(100 * np.abs(across).max() / np.ptp(along))


def view_basis(basis, unit_ray):
    """Tilt the level basis about its right axis so the view centers on a chosen ray."""
    right, down, forward = basis.T
    target = unit_ray - right * (unit_ray @ right)
    target /= np.linalg.norm(target)
    return np.column_stack([right, np.cross(target, right), target])


def overlay(image, named, path):
    canvas = image.copy()
    for points in named.values():
        for x, y in points:
            cv2.circle(canvas, (int(round(x)), int(round(y))), 1, (0, 0, 255), -1)
    cv2.imwrite(str(path), canvas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('median', type=Path)
    parser.add_argument('--lines', type=Path, default=Path(__file__).with_name('configs') / 'lens-lines-cancha3.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--overlay', type=Path)
    parser.add_argument('--lens', type=Path, help='Write the selected lens here for the viewer')
    args = parser.parse_args()
    image = cv2.imread(str(args.median))
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    config = json.loads(args.lines.read_text())['lines']
    named = {line['name']: snap_line(gray, line) for line in config}
    if args.overlay:
        overlay(image, named, args.overlay)
    circle = image_circle(image)
    centered = (circle['cx'], circle['cy'], 363., 0., 0.)
    candidates = {'all free': ((0, 1, 2, 3, 4), INITIAL), 'center=circle f k1 k2': ((2, 3, 4), centered),
                  'center=circle f k1': ((2, 3), centered), 'center=circle f': ((2,), centered)}
    holdout = {name: leave_one_out(named, free, base) for name, (free, base) in candidates.items()}
    worst = {name: max(line['rms_degrees'] for line in table.values()) for name, table in holdout.items()}
    # Lines fix the distortion shape but barely its angular scale, so prefer what generalizes.
    selected = min(worst, key=worst.get)
    params = fit(list(named.values()), *candidates[selected])
    basis = gravity_basis(named, params)
    view = view_basis(basis, rays(np.array([PITCH_CENTER_PIXEL]), params)[0])
    sideline = rays(named['near-sideline'], params)
    lens = {
        'model': 'OpenCV fisheye: r = f*(theta + k1*theta^3 + k2*theta^5), k3=k4=0',
        'status': 'provisional: lines only, angular scale awaits measured pitch dimensions',
        'image_size': image.shape[1::-1],
        'circle_radius': round(circle['radius'] - 3, 1),
        'params': dict(zip(('cx', 'cy', 'f', 'k1', 'k2'), (round(float(v), 5) for v in params))),
        'level_basis_columns': basis.tolist(),
        'view_basis_columns': view.tolist(),
    }
    report = {
        'lens': lens,
        'selected': selected,
        'selection_rule': 'smallest worst long-line leave-one-out residual',
        'worst_holdout_degrees': worst,
        'image_circle': circle,
        'point_counts': {name: len(points) for name, points in named.items()},
        'fit_rms_degrees': {name: rms_degrees(line_residuals(points, params)) for name, points in named.items()},
        'leave_one_out': holdout,
        'previous_f363_center512_rms_degrees': {name: rms_degrees(line_residuals(named[name], INITIAL)) for name in LONG_LINES},
        'near_sideline_output_deviation_percent': {
            projection: straightness_percent(view_coordinates(sideline, view, projection))
            for projection in ('rectilinear', 'pannini')},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    if args.lens:
        args.lens.write_text(json.dumps(lens, indent=2) + '\n')
    print('selected', selected, lens['params'])
    print('worst holdout', {k: round(v, 3) for k, v in worst.items()})
    print('selected holdout', {k: round(v['rms_degrees'], 3) for k, v in holdout[selected].items()})
    print('previous f363', {k: round(v, 3) for k, v in report['previous_f363_center512_rms_degrees'].items()})
    print('sideline deviation %', report['near_sideline_output_deviation_percent'])
    print('view basis', np.round(view, 3).tolist())


if __name__ == '__main__':
    main()
