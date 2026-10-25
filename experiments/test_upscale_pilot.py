"""Offline coverage of tile boundaries and native coordinate stitching."""
import unittest
try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None
from upscale_pilot import tiled


@unittest.skipIf(np is None, 'Optional experiment dependencies unavailable')
class TilingTests(unittest.TestCase):
    def test_nondivisible_shape_matches_full_frame_with_local_context(self):
        image = np.random.default_rng(17).integers(0, 256, (31, 37, 3), dtype=np.uint8)
        for scale in (2, 4):
            def infer(part):
                # A local filter actually depends on context across core boundaries.
                blurred = cv2.blur(part, (3, 3), borderType=cv2.BORDER_REFLECT_101)
                return np.repeat(np.repeat(blurred, scale, axis=0), scale, axis=1)
            actual = tiled(image, scale, infer, core=8, context=2)
            np.testing.assert_array_equal(actual, infer(image))

    def test_coordinate_mismatch_and_resource_limit_fail_explicitly(self):
        image = np.zeros((11, 13, 3), dtype=np.uint8)
        with self.assertRaisesRegex(ValueError, 'native-scale'):
            tiled(image, 2, lambda part: part, core=8, context=2)
        with self.assertRaisesRegex(ValueError, 'pixel limit'):
            tiled(np.zeros((1025, 1, 3), dtype=np.uint8), 4, lambda part: part)
        with self.assertRaises(TimeoutError):
            tiled(image, 2, lambda part: part, deadline=0)


if __name__ == '__main__':
    unittest.main()
