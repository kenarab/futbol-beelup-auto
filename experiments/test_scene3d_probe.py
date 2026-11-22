import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import scene3d_page
import scene3d_probe as sp

LENS = {"circle_radius": 504.2, "params": {"cx": 514.7, "cy": 508.2, "f": 421.8, "k1": -0.0778, "k2": 0.0}}
BASIS = np.eye(3)


class Rotations(unittest.TestCase):
    def test_every_view_is_a_pure_rotation_with_shared_centre(self):
        for yaw, pitch in sp.VIEWS.values():
            R = sp.rotation(BASIS, yaw, pitch)
            np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(R), 1.0, places=12)

    def test_centre_view_axis_maps_to_lens_centre(self):
        rays, _ = sp.view_rays(4, 2, 80)
        x, y, th = sp.fisheye_project(np.array([0.0, 0.0, 1.0]), LENS["params"])
        self.assertAlmostEqual(float(x), 514.7)
        self.assertAlmostEqual(float(y), 508.2)
        self.assertEqual(float(th), 0.0)

    def test_yaw_moves_view_centre_by_that_angle(self):
        R = sp.rotation(BASIS, 40, 0)
        axis = R @ np.array([0.0, 0.0, 1.0])
        self.assertAlmostEqual(math.degrees(math.acos(axis[2])), 40.0, places=9)

    def test_view_rays_span_requested_fov(self):
        rays, fx = sp.view_rays(518, 388, 80)
        edge = math.degrees(math.atan(abs(rays[0, 0, 0]))) + math.degrees(math.atan(0.5 / fx))
        self.assertAlmostEqual(edge, 40.0, places=1)

    def test_rays_outside_image_circle_are_masked(self):
        rays, _ = sp.view_rays(64, 48, 80)
        _, _, ok = sp.remap_maps(LENS, sp.rotation(BASIS, 0, 85), rays)
        self.assertFalse(ok[0].any())
        _, _, ok = sp.remap_maps(LENS, sp.rotation(BASIS, 0, 0), rays)
        self.assertTrue(ok.all())


class Naming(unittest.TestCase):
    def test_fractional_seconds_keep_distinct_files(self):
        folder = Path("out")
        names = {p.name for t in (938.0, 938.5, 939.0) for p in sp.run_files(folder, "vitl9", t)}
        self.assertEqual(names, {f"rot-vitl9-{t}.{e}" for t in ("938", "938.5", "939") for e in ("npz", "json")})

    def test_page_builds_end_to_end_from_two_fractional_frames(self):
        rays, _ = sp.view_rays(24, 18, 80)
        with tempfile.TemporaryDirectory() as d:
            run, vendor = Path(d) / "run", Path(d) / "vendor"
            run.mkdir(); vendor.mkdir()
            for name in scene3d_page.VENDOR:  # fake vendor files with matching pinned hashes
                (vendor / name).write_text("x")
            original = dict(scene3d_page.VENDOR)
            scene3d_page.VENDOR.update({n: __import__("hashlib").sha256(b"x").hexdigest() for n in original})
            try:
                for t in (938.0, 938.5):
                    arrays, views = {}, {}
                    for n, (y, p) in sp.VIEWS.items():
                        R = sp.rotation(BASIS, y, p)
                        arrays.update({f"{n}_R": R, f"{n}_img": np.full((18, 24, 3), 90, np.uint8),
                                       f"{n}_pts": ((rays @ R.T) * (5 + t - 938)).astype(np.float16),
                                       f"{n}_mask": np.ones((18, 24), bool), f"{n}_normal": np.zeros((18, 24, 3), np.float16)})
                        views[n] = {"infer_s": 1.0, "scale_to_centre": 1.0, "median_disagreement_pct": 0.0}
                    npz, js = sp.run_files(run, "vitl", t)
                    np.savez_compressed(npz, **arrays)
                    js.write_text(json.dumps({"fov_x_deg": 80, "load_s": 1, "views": views}))
                out = Path(d) / "page.html"
                argv = ["x", "--run-dir", str(run), "--times", "938,938.5", "--tags", "vitl", "--match", "1",
                        "--vendor", str(vendor), "--output", str(out)]
                old, sys.argv = sys.argv, argv
                try:
                    scene3d_page.main()
                finally:
                    sys.argv = old
            finally:
                scene3d_page.VENDOR.clear(); scene3d_page.VENDOR.update(original)
            html = out.read_text()
            data = json.loads(html.split("const DATA = ", 1)[1].split(";\n", 1)[0])
            self.assertEqual([f["t"] for f in data["frames"]], [938.0, 938.5])
            self.assertEqual(data["views"], list(sp.VIEWS))
            first, second = [f["models"]["vitl"] for f in data["frames"]]
            self.assertEqual(first["reference_time_s"], 938)
            self.assertEqual(second["reference_time_s"], 938)
            self.assertEqual(first["normalization_radius"], second["normalization_radius"])
            self.assertGreater(second["raw_median_radius"], first["raw_median_radius"])
            self.assertEqual([v["depth_display_limits"] for v in first["views"]],
                             [v["depth_display_limits"] for v in second["views"]])


class Scripts(unittest.TestCase):
    def test_scripts_start_in_isolated_mode(self):
        import subprocess
        for script in ("scene3d_page.py", "scene3d_probe.py"):
            done = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name(script)), "--help"],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)


class SharedRays(unittest.TestCase):
    def setUp(self):
        self.w, self.h = 64, 48
        self.rays, self.fx = sp.view_rays(self.w, self.h, 80)
        self.r = 2.0 + np.random.default_rng(1).random((self.h, self.w))
        self.mask = np.ones((self.h, self.w), bool)

    def test_identical_view_has_unit_scale_and_no_disagreement(self):
        s, d, n = sp.shared_ray_scale(self.rays, self.r, self.r, self.mask, self.mask, self.fx, self.w, self.h)
        self.assertAlmostEqual(s, 1.0)
        self.assertAlmostEqual(d, 0.0)
        self.assertEqual(n, self.w * self.h)

    def test_scaled_view_recovers_the_scale(self):
        s, d, _ = sp.shared_ray_scale(self.rays, self.r / 3, self.r, self.mask, self.mask, self.fx, self.w, self.h)
        self.assertAlmostEqual(s, 3.0, places=9)
        self.assertAlmostEqual(d, 0.0, places=9)

    def test_no_overlap_is_reported_not_aligned(self):
        behind = self.rays * np.array([1, 1, -1])
        s, d, n = sp.shared_ray_scale(behind, self.r, self.r, self.mask, self.mask, self.fx, self.w, self.h)
        self.assertTrue(math.isnan(s) and math.isnan(d))
        self.assertEqual(n, 0)


class Page(unittest.TestCase):
    def test_fixed_reference_preserves_known_scale_change(self):
        rng = np.random.default_rng(12)
        pts = rng.normal(size=(400, 3)); pts[:, 2] += 5
        colors, ids = np.zeros((400, 3)), np.zeros(400)
        first, _, _ = scene3d_page.quantise((pts, colors, ids), reference_radius=5)
        second, _, _ = scene3d_page.quantise((pts*1.2, colors, ids), reference_radius=5)
        ratio = np.median(np.linalg.norm(second.astype(float), axis=1) / np.linalg.norm(first.astype(float), axis=1))
        self.assertAlmostEqual(ratio, 1.2, delta=.001)

    def test_constant_radius_cloud_and_invalid_inputs(self):
        pts = np.tile([0., 0., 5.], (20, 1))
        colors, ids = np.zeros((20, 3)), np.zeros(20)
        encoded, _, _ = scene3d_page.quantise((pts, colors, ids))
        self.assertEqual(len(encoded), 20)
        self.assertTrue((encoded[:, 2] == scene3d_page.QUANT).all())
        for radius in (0, -1, float('nan'), float('inf'), .01):
            with self.assertRaises(ValueError):
                scene3d_page.quantise((pts, colors, ids), reference_radius=radius)
        for broken in (np.zeros_like(pts), np.full_like(pts, np.nan)):
            with self.assertRaises(ValueError):
                scene3d_page.quantise((broken, colors, ids))

    def test_fixed_depth_color_limits_do_not_hide_scale_change(self):
        pts = np.zeros((8, 10, 3)); pts[..., 2] = np.linspace(3, 9, 80).reshape(8, 10)
        mask = np.ones((8, 10), bool)
        limits = scene3d_page.depth_limits(pts, mask)
        first = scene3d_page.depth_rgb(pts, mask, limits)
        changed = scene3d_page.depth_rgb(pts*1.2, mask, limits)
        self.assertFalse(np.array_equal(first, changed))

    def test_vendor_hash_mismatch_stops(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "three.min.js").write_text("not three")
            with self.assertRaises(SystemExit):
                scene3d_page.vendor_script(Path(d), "three.min.js")

    def test_quantise_normalises_median_radius(self):
        rng = np.random.default_rng(2)
        pts = rng.normal(size=(1000, 3)) * 5
        q, c, v = scene3d_page.quantise((pts, np.zeros((1000, 3)), np.zeros(1000)))
        r = np.linalg.norm(q.astype(float), axis=1)
        self.assertAlmostEqual(float(np.median(r)) / scene3d_page.QUANT, 1.0, delta=0.01)
        self.assertEqual(len(q), len(c))

    def test_edge_mask_marks_only_depth_jumps(self):
        pts = np.zeros((6, 8, 3)); pts[..., 2] = 5.0
        pts[:, 4:, 2] = 8.0  # object/background boundary between columns 3 and 4
        e = scene3d_page.edge_mask(pts)
        self.assertTrue(e[:, 3:5].all())
        self.assertFalse(e[:, :3].any() or e[:, 5:].any())

    def test_each_ray_has_exactly_one_owner_view(self):
        rays, _ = sp.view_rays(40, 30, 80)
        rots = [sp.rotation(BASIS, y, p) for y, p in sp.VIEW_SETS[9].values()]
        views = [(rays @ R.T) * 3.0 for R in rots]
        owners = [[scene3d_page.owner_mask(v, rots, k, 80, 40, 30) for k in range(len(rots))] for v in views]
        for i, own in enumerate(owners):
            self.assertTrue((np.sum(own, axis=0) == 1).all())
            self.assertTrue(own[i][15, 20])  # own centre pixel belongs to its own view

    def test_template_has_no_external_loads(self):
        html = scene3d_page.TEMPLATE.read_text()
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        for slot in ("/*THREE*/", "/*ORBIT*/", "/*DATA*/null"):
            self.assertIn(slot, html)


if __name__ == "__main__":
    unittest.main()
