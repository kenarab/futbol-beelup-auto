"""Bounded synthetic sequence and report-serving regressions; no neural models."""
import http.client
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
import unittest

import numpy as np

import match_viewer
import optical_sweep


class ReportRoute(unittest.TestCase):
    def test_suffix_keeps_numeric_groups_and_rejects_traversal(self):
        match = match_viewer.SCENE3D_NAME.fullmatch('cancha3d-938-942-barrido.html')
        self.assertEqual(match.groups(), ('938', '942'))
        for name in ('cancha3d-938.html', 'cancha3d-938-941.5.html'):
            self.assertIsNotNone(match_viewer.SCENE3D_NAME.fullmatch(name))
        for name in ('../cancha3d-938-942-barrido.html', 'cancha3d-938-../x.html',
                     'cancha3d-938-x/y.html', 'cancha3d-938-x.html\n',
                     'cancha3d-938-' + 'x' * 49 + '.html', 'cancha3d-938-x.js'):
            self.assertIsNone(match_viewer.SCENE3D_NAME.match(name), name)

    def test_report_is_listed_and_served_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'outputs/scene3d-37434351'
            folder.mkdir(parents=True)
            name = 'cancha3d-938-942-barrido.html'
            body = b'<!doctype html><title>Local report</title>'
            (folder / name).write_bytes(body)
            (folder / 'cancha3d-938-secret.txt').write_text('not a report')
            self.assertEqual(match_viewer.scene3d_pages(root, '37434351'),
                             [{'time': 938, 'end': 942., 'name': name}])
            server = match_viewer.make_server(root, root / 'rosters', '127.0.0.1', 0)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                client = http.client.HTTPConnection('127.0.0.1', server.server_address[1])
                client.request('GET', f'/media/scene3d/37434351/{name}')
                reply = client.getresponse()
                self.assertEqual((reply.status, reply.read()), (200, body))
                client.close()
                client = http.client.HTTPConnection('127.0.0.1', server.server_address[1])
                client.request('GET', '/media/scene3d/37434351/../secret.txt')
                reply = client.getresponse()
                self.assertEqual(reply.status, 404)
                reply.read()
                client.close()
            finally:
                server.shutdown()
                server.server_close()
                worker.join()


class Interchange(unittest.TestCase):
    def test_pack_rejects_wrong_source_calibration_and_preserves_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            lens = folder / 'lens.json'
            lens.write_text(json.dumps({'image_size': [100, 100]}))
            target = folder / 'existing.bin'
            target.write_bytes(b'preserve')
            with self.assertRaises(ValueError):
                optical_sweep.pack(folder, lens, target)
            self.assertEqual(target.read_bytes(), b'preserve')

    @unittest.skipUnless(os.environ.get('RAY_SWEEP_ENGINE'), 'set compiled engine path for CPU integration')
    def test_uniform_sphere_sequence_has_consistent_coverage_and_consensus(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            block = folder / 'synthetic.bin'
            with block.open('wb', buffering=1 << 20) as stream:
                stream.write(b'FSWEEP01' + struct.pack('<6I', 8, 9, 16, 16, 256, 2))
                stream.write(struct.pack('<7d', 512., 512., 420., 0., 0., 500., 80.))
                stream.write(np.tile(np.eye(3, dtype='<f8'), (9, 1, 1)).tobytes())
                for frame in range(8):
                    stream.write(struct.pack('<d', 938 + frame / 2))
                    for view in range(9):
                        # Known persistent scale differences, recovered by the first-frame graph.
                        radius = (2 + frame * .1) * (1 + view * .1)
                        stream.write(np.full(256, radius, dtype='<f4').tobytes())
                        stream.write(bytes([1]) * 256)
                        stream.write(bytes([70, 110, 80]) * 256)
            target = folder / 'render'
            run = subprocess.run([os.environ['RAY_SWEEP_ENGINE'], str(block), str(target)],
                                 capture_output=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            metrics = json.loads((target / 'metrics.json').read_text())
            self.assertEqual(metrics['graph_edges'], 36)
            self.assertEqual(metrics['video_frames'], 96)
            for view, scale in enumerate(metrics['frozen_scales']):
                self.assertAlmostEqual(scale, 1.2 / (1 + view * .1), places=5)
            for frame in metrics['frame_metrics']:
                self.assertEqual(len(set(frame['covered'])), 1)
                self.assertGreater(frame['covered'][0], 0)
                self.assertLess(frame['consensus_median_abs_log_residual'], 1e-6)
            for name in ('optical', 'inspection'):
                self.assertEqual((target / f'{name}.rgb').stat().st_size, 1296 * 324 * 3 * 96)
            # A completed block cannot be overwritten by an accidental rerun.
            rerun = subprocess.run([os.environ['RAY_SWEEP_ENGINE'], str(block), str(target)],
                                   capture_output=True, timeout=10)
            self.assertNotEqual(rerun.returncode, 0)
            # Points-only export must reuse exactly the same consensus and omit raw videos.
            from consensus_page import read_clouds, RECORD
            point_dir = folder / 'points'
            subprocess.run([os.environ['RAY_SWEEP_ENGINE'], str(block), str(point_dir), '--points-only'],
                           check=True, capture_output=True, timeout=30)
            _, reference, frames = read_clouds(point_dir / 'consensus.bin')
            self.assertAlmostEqual(reference, 2.4, places=5)
            for index, frame in enumerate(frames):
                self.assertEqual(frame['n'], metrics['frame_metrics'][index]['covered'][2])
                array = np.frombuffer(frame['records'], dtype=RECORD)
                np.testing.assert_allclose(np.linalg.norm(array['xyz'], axis=1), 2.4 + .12 * index, atol=1e-5)
                self.assertTrue((array['rgb'] == [70, 110, 80]).all())
            self.assertFalse((point_dir / 'optical.rgb').exists())
            self.assertFalse((point_dir / 'inspection.rgb').exists())


if __name__ == '__main__':
    unittest.main()
