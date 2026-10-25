"""Fit one equidistant focal parameter to reviewed pixels on a straight line.

This is a one-line geometric hypothesis, not independent camera calibration.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path


def line_fit(points):
    import numpy as np
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 5 or not np.isfinite(points).all():
        raise ValueError('Need at least five finite, reviewed 2D line points.')
    xy = points - [512, 512]
    radius = np.linalg.norm(xy, axis=1)
    if np.any(radius == 0) or len(np.unique(points, axis=0)) < 5:
        raise ValueError('Line points must be distinct and away from the assumed lens center.')
    spread = np.linalg.svd(points - points.mean(axis=0), compute_uv=False)
    if spread[1] <= spread[0] * 1e-6:
        raise ValueError('Collinear image points do not constrain this focal fit.')
    direction = xy / radius[:, None]

    def error(focal):
        theta = radius / focal
        rays = np.column_stack([direction * np.sin(theta)[:, None], np.cos(theta)])
        singular = np.linalg.svd(rays, compute_uv=False)
        return float(singular[-1] / singular[-2]) if singular[-2] > 1e-12 else float('inf')

    relative_error, focal = min((error(f), float(f)) for f in np.linspace(220, 550, 661))
    return {'f_pixels': focal, 'effective_input_fov_degrees': float(np.degrees(1024 / focal)),
            'relative_planarity_error': relative_error,
            'default_180_degree_relative_error': error(1024 / np.pi),
            'assumed_center': [512, 512], 'points': len(points),
            'search': {'minimum_focal': 220, 'maximum_focal': 550, 'step': 0.5},
            'limitation': 'Fit to one reviewed line only; unknown lens model, center and independent-line accuracy.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--points', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    temporary = (Path.home() / 'home.codex/tmp').resolve()
    if any(Path(os.environ.get(k, '')).resolve() != temporary for k in ('TMPDIR', 'TMP', 'TEMP')):
        parser.error('Use the mandated temporary root.')
    if temporary not in args.output.resolve().parents or args.output.exists():
        parser.error('Choose a new result file under the task temporary root.')
    raw = args.points.read_bytes()
    result = line_fit(json.loads(raw)['selected_points'])
    result.update(input_sha256=hashlib.sha256(raw).hexdigest(), input=str(args.points.resolve()))
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
