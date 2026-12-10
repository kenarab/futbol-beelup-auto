import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import iso_view
import test_fisheye_metric_fit as synthetic


class IsoView(unittest.TestCase):
    def setUp(self):
        self.median = np.full((1024, 1024, 3), 90, np.uint8)
        self.scene = iso_view.Scene(synthetic.TRUE, synthetic.CENTER, self.median)

    def test_output_has_no_perspective(self):
        near = np.subtract(self.scene.to_output(10, 1), self.scene.to_output(5, 1))
        far = np.subtract(self.scene.to_output(10, 13), self.scene.to_output(5, 13))
        np.testing.assert_array_equal(near, far)
        near_height = self.scene.to_output(10, 1)[1] - self.scene.to_output(10, 1, 2)[1]
        far_height = self.scene.to_output(10, 13)[1] - self.scene.to_output(10, 13, 2)[1]
        self.assertEqual(near_height, far_height)

    def test_foot_is_the_ground_point_nearest_the_camera(self):
        camera = np.array([0., 0., 4.])
        body = np.array([[0, 5, 0], [0, 6, 0], [0, 9, 0], [.3, 7, 0]], dtype=float)
        foot, width = iso_view.foot_and_width(body, camera)
        np.testing.assert_array_equal(foot, body[0])
        self.assertGreaterEqual(width, .8)

    def test_foreground_ignores_a_shadow_and_finds_a_shirt(self):
        grass = np.zeros((60, 60, 3), np.uint8)
        grass[:] = (90, 120, 90)
        frame = grass.copy()
        frame[10:20, 10:20] = (70, 94, 70)
        frame[35:50, 35:50] = (240, 240, 240)
        mask = iso_view.foreground(frame, grass)
        self.assertEqual(mask[15, 15], 0)
        self.assertEqual(mask[42, 42], 255)

    def test_a_player_keeps_one_card_size_near_and_far(self):
        q = synthetic.TRUE
        frame = self.median.copy()
        heights = []
        for y in (2., 12.):
            base = iso_view.fm.project([(15, y, 0)], q, synthetic.CENTER)[0]
            head = iso_view.fm.project([(15, y, 1.8)], q, synthetic.CENTER)[0]
            cv2.line(frame, tuple(int(v) for v in base), tuple(int(v) for v in head), (255, 255, 255), 5)
            canvas = self.scene.pitch.copy()
            mask = iso_view.foreground(frame, self.median)
            iso_view.draw_card(self.scene, canvas, frame, mask, np.array([15., y, 0.]), 1.)
            changed = np.where(np.abs(canvas.astype(int) - self.scene.pitch).max(axis=2) > 40)
            heights.append(changed[0].max() - changed[0].min())
            frame = self.median.copy()
        self.assertLess(abs(heights[0] - heights[1]), .15 * max(heights))


if __name__ == '__main__':
    unittest.main()
