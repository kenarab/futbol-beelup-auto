"""Known-geometry checks, separate from unverified real-camera calibration."""
import unittest

import numpy as np

from fisheye_line_fit import line_fit


class LineGeometryTests(unittest.TestCase):
    def test_known_focal_recovered_from_synthetic_straight_lines(self):
        for y, z in [(-.8, 1.0), (.7, .6)]:
            x = np.linspace(-1.2, 1.2, 35)
            xy = np.column_stack([x, np.full_like(x, y)])
            radius = np.linalg.norm(xy, axis=1)
            theta = np.arctan2(radius, z)
            pixels = [512,512] + 363 * theta[:,None] * xy / radius[:,None]
            result = line_fit(pixels)
            self.assertEqual(result['f_pixels'], 363)
            self.assertLess(result['relative_planarity_error'], 1e-12)
            self.assertGreater(result['default_180_degree_relative_error'], .001)

    def test_invalid_and_degenerate_review_points_rejected(self):
        for points in ([[1,2]]*5, [[512,512]]*6, [[1,2],[3,4]],
                       [[1,float('nan')]]*6, [1,2,3],
                       [[500,512],[510,512],[520,512],[530,512],[540,512]]):
            with self.assertRaises(ValueError):
                line_fit(points)


if __name__ == '__main__':
    unittest.main()
