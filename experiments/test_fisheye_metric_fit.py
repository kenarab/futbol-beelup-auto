import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fisheye_metric_fit as m

CENTER = (512., 510.)
TILT = np.radians(61)
R = np.column_stack([[1, 0, 0], [0, -np.sin(TILT), np.cos(TILT)], [0, -np.cos(TILT), -np.sin(TILT)]])
TRUE = np.array([400., -.05, *cv2.Rodrigues(R)[0].ravel(), 15., -.4, 4., 30., 14., 7., 5., 3., 2.])


def synthetic():
    model = m.world_points(TRUE)
    points = {name: m.project([value], TRUE, CENTER)[0] for name, value in model.items()}
    def line(start, end):
        return m.project(np.linspace(start, end, 40), TRUE, CENTER)
    L, W = TRUE[8], TRUE[9]
    return {'points': points, 'near-sideline': line((1, 0, 0), (L - 1, 0, 0)),
            'right-end-line': line((L, 1, 0), (L, W - 1, 0)), 'far-grass-edge': line((1, W, 0), (L - 1, W, 0))}


class MetricFit(unittest.TestCase):
    def test_recovers_pose_and_pitch_from_a_perturbed_start(self):
        start = TRUE.copy()
        start[[0, 1, 5, 8, 9, 11]] += (-25, .03, 1.5, -2, 1, .7)
        fitted, residual = m.fit(start, [i for i in range(12) if i != 7], synthetic(), CENTER)
        self.assertLess(float(residual @ residual), 1e-3)
        np.testing.assert_allclose(fitted[[0, 5, 8, 9, 11]], TRUE[[0, 5, 8, 9, 11]], atol=.05)

    def test_held_out_mark_is_predicted_and_a_moved_mark_is_exposed(self):
        data = synthetic()
        _, marks = m.holdout(TRUE, [i for i in range(12) if i != 7], data, CENTER)
        self.assertLess(max(marks.values()), .1)
        data['points']['center-mark'] = data['points']['center-mark'] + (30, 0)
        _, marks = m.holdout(TRUE, [i for i in range(12) if i != 7], data, CENTER)
        self.assertGreater(marks['center-mark'], 20)

    def test_lens_config_basis_is_right_handed_and_level(self):
        lens = m.lens_config(TRUE, CENTER, {})
        basis = np.array(lens['level_basis_columns'])
        self.assertAlmostEqual(np.linalg.det(basis), 1, places=6)
        np.testing.assert_allclose(basis[:, 1], -R[:, 2], atol=1e-6)


if __name__ == '__main__':
    unittest.main()
