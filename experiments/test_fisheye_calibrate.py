import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import fisheye_calibrate as fc

TRUE = (505., 518., 340., -.03, .004)


def project_line(start, end, params=TRUE, count=40):
    cx, cy, f, k1, k2 = params
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], dtype=float)
    points = np.linspace(start, end, count).reshape(-1, 1, 3)
    image, _ = cv2.fisheye.projectPoints(points, np.zeros(3), np.zeros(3), K, np.array([k1, k2, 0, 0], dtype=float))
    return image.reshape(-1, 2)


LINES = {
    'near-sideline': project_line((-6, 3, 1.5), (6, 3, 1.5)),
    'left-box-front': project_line((-5, -2, 3), (-3, 3, 3)),
    'right-box-front': project_line((5, -2, 3), (3, 3, 3)),
    'right-end-line': project_line((4, -4, 2), (6, 2, 2)),
    'far-grass-edge': project_line((-6, -3, 2.5), (6, -3, 2.5)),
    'post-a': project_line((-2, -1, 1), (-2, 1, 1)),
}


class LineFit(unittest.TestCase):
    def test_lines_fix_center_and_straightness_but_only_roughly_the_angular_scale(self):
        fitted = fc.fit(list(LINES.values()))
        self.assertAlmostEqual(fitted[0], TRUE[0], delta=.5)
        self.assertAlmostEqual(fitted[1], TRUE[1], delta=.5)
        self.assertLess(fc.rms_degrees(np.concatenate([fc.line_residuals(p, fitted) for p in LINES.values()])), 1e-3)
        probe = np.linspace(100, 480, 20)
        points = np.column_stack([TRUE[0] + probe, np.full(20, TRUE[1])])
        angle_error = np.abs(fc.rays(points, fitted) - fc.rays(points, TRUE)).max()
        self.assertLess(angle_error, .02)  # known ambiguity: nearby f and k make lines equally straight

    def test_rectilinear_keeps_a_line_straight_and_pannini_does_not(self):
        points = fc.rays(LINES['near-sideline'], TRUE)
        basis = fc.view_basis(np.eye(3), np.array([0., .2, .98]) / np.linalg.norm([0., .2, .98]))
        self.assertLess(fc.straightness_percent(fc.view_coordinates(points, basis, 'rectilinear')), 1e-6)
        self.assertGreater(fc.straightness_percent(fc.view_coordinates(points, basis, 'pannini')), 1)

    def test_wrong_lens_leaves_holdout_residual_that_the_fit_removes(self):
        wrong = fc.rms_degrees(fc.line_residuals(LINES['near-sideline'], (512., 512., 300., 0., 0.)))
        held = fc.leave_one_out(LINES, (0, 1, 2, 3, 4))['near-sideline']['rms_degrees']
        self.assertGreater(wrong, 10 * held)

    def test_image_circle(self):
        image = np.zeros((1024, 1024, 3), np.uint8)
        cv2.circle(image, (508, 515), 490, (200, 200, 200), -1)
        circle = fc.image_circle(image)
        self.assertAlmostEqual(circle['cx'], 508, delta=1)
        self.assertAlmostEqual(circle['radius'], 490, delta=3)  # blur biases the radius, not the center


if __name__ == '__main__':
    unittest.main()
