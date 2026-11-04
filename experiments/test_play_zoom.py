import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import play_zoom


class MotionWeights(unittest.TestCase):
    def test_near_rows_weigh_less_and_mask_excludes_trees(self):
        weights = play_zoom.apparent_size_weights(360)
        self.assertGreater(float(weights[100, 0]), float(weights[300, 0]))
        mask = play_zoom.pitch_mask(360, 640)
        self.assertEqual(mask[10, 320], 0)
        self.assertEqual(mask[300, 320], 255)


class CameraPath(unittest.TestCase):
    def test_widens_ahead_of_long_move_and_stays_in_canvas(self):
        fps = 25
        focus = np.full((400, 2), (200., 300.))
        focus[200:] = (1100., 300.)
        views = play_zoom.camera_path(focus, fps)
        width = views[:, 2]
        self.assertAlmostEqual(width[0], play_zoom.MIN_WIDTH, places=3)
        self.assertGreater(width[190], width[100] + 200)
        self.assertAlmostEqual(width[-1], play_zoom.MIN_WIDTH, places=3)
        height = width * play_zoom.CANVAS[1] / play_zoom.CANVAS[0]
        self.assertTrue(np.all(views[:, 0] >= 0) and np.all(views[:, 0] + width <= play_zoom.CANVAS[0] + 1e-6))
        self.assertTrue(np.all(views[:, 1] >= 0) and np.all(views[:, 1] + height <= play_zoom.CANVAS[1] + 1e-6))

    def test_viewport_maps_match_canvas_and_scale(self):
        basis = np.eye(3)
        mx, my = play_zoom.viewport_maps(basis, (100., 50., 640.), (640, 360))
        fx, fy = play_zoom.viewport_maps(basis, (0., 0., 1280.), (1280, 720))
        self.assertAlmostEqual(float(mx[0, 0]), float(fx[50, 100]), places=2)
        self.assertAlmostEqual(float(my[0, 0]), float(fy[50, 100]), places=2)


if __name__ == '__main__':
    unittest.main()
