import unittest
from fluid_replay import bracket, validate_pts


class SourceTiming(unittest.TestCase):
    def test_native_cadence_jitter_is_recorded_but_missing_frame_gap_rejected(self):
        pts=[938+i/25+(0.01 if i%3==1 else 0.) for i in range(100)]
        report=validate_pts(pts)
        self.assertAlmostEqual(report['minimum_step'],.03)
        self.assertAlmostEqual(report['maximum_step'],.05)
        pts[50]+=0.08
        with self.assertRaises(ValueError):validate_pts(pts)

    def test_fractional_requests_use_actual_matched_frame_times(self):
        keys=[{'matched_pts':t} for t in (938.,938.52,939.,939.52,940.,940.52,941.,941.52)]
        a,b,weight=bracket(938.5,keys)
        self.assertEqual((a,b),(0,1))
        self.assertAlmostEqual(weight,.5/.52)
        self.assertEqual(bracket(938.52,keys),(1,2,0.))
        self.assertEqual(bracket(941.96,keys),(7,7,0.))

    def test_outside_left_endpoint_is_clamped_without_negative_weights(self):
        keys=[{'matched_pts':938.+i/2} for i in range(8)]
        self.assertEqual(bracket(937.99,keys),(0,0,0.))
