import json
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np
import consensus_page as page


def fixture():
    header = b'FSWPC001' + struct.pack('<I', 8) + np.eye(3, dtype='<f8').tobytes() + struct.pack('<d', 2.)
    record = struct.pack('<fff4B', 1., 2., 3., 70, 110, 80, 2)
    return header + b''.join(struct.pack('<dI', 938 + i / 2, 1) + record for i in range(8))


class CloudFormat(unittest.TestCase):
    def test_exact_positions_colors_time_and_binary_ply(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cloud.bin'
            path.write_bytes(fixture())
            basis, reference, frames = page.read_clouds(path)
            self.assertEqual(basis, np.eye(3).tolist())
            self.assertEqual(reference, 2.)
            self.assertEqual([f['time'] for f in frames], [938 + i / 2 for i in range(8)])
            array = np.frombuffer(frames[0]['records'], dtype=page.RECORD)
            np.testing.assert_array_equal(array['xyz'][0], [1., 2., 3.])
            ply = Path(tmp) / 'model.ply'
            page.write_ply(ply, frames[0])
            header, data = ply.read_bytes().split(b'end_header\n', 1)
            self.assertIn(b'element vertex 1', header)
            self.assertEqual(len(data), 15)
            self.assertEqual(struct.unpack('<fff3B', data), (1., 2., 3., 70, 110, 80))

    def test_rejects_truncation_trailing_data_invalid_counts_and_coordinates(self):
        original = fixture()
        bad_coordinate = bytearray(original)
        struct.pack_into('<f', bad_coordinate, 104, float('nan'))
        bad_count = bytearray(original)
        struct.pack_into('<I', bad_count, 100, 65537)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cloud.bin'
            for data in (b'', original[:-1], original + b'x', bytes(bad_coordinate), bytes(bad_count)):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    page.read_clouds(path)

    def test_cpu_estimate_keeps_device_and_sampling_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            for i in range(8):
                (source / f'rot-vitl9-{938+i/2:g}.json').write_text(json.dumps({
                    'device': 'cpu', 'views': {str(v): {'infer_s': 2.} for v in range(9)}}))
            estimate = page.runtime_estimate(source)
            self.assertEqual(estimate['ten_minutes_at_2fps_hours'], 6.)
            self.assertEqual(estimate['ten_minutes_at_1fps_hours'], 3.)
            self.assertIn('GPU unmeasured', estimate['limits'])
