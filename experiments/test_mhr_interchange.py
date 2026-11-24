"""Corrupted/private interchange must fail before body fitting or model imports."""
import struct
import tempfile
import unittest
from pathlib import Path
from mhr_body_probe import read_targets
from mhr_motion_probe import read_sequence


class InterchangeTests(unittest.TestCase):
    def file(self,data):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup);p=Path(folder.name)/'input.bin';p.write_bytes(data);return p

    def test_targets_truncated_header(self):
        with self.assertRaises(ValueError):read_targets(self.file(b'MHRTGT01'))

    def test_targets_missing_record(self):
        with self.assertRaises(ValueError):read_targets(self.file(b'MHRTGT01'+struct.pack('<Id3d',1,900.,1.,2.,3.)))

    def test_sequence_rejects_trailing_bytes(self):
        data=b'MHRTSEQ1'+struct.pack('<I3dddI',1,1.,2.,3.,900.,0.,0)
        camera,frames=read_sequence(self.file(data));self.assertEqual(camera,(1.,2.,3.));self.assertEqual(frames,[(900.,0.,[])])
        with self.assertRaises(ValueError):read_sequence(self.file(data+b'x'))

    def test_sequence_rejects_truncated_frame(self):
        with self.assertRaises(ValueError):read_sequence(self.file(b'MHRTSEQ1'+struct.pack('<I3d',1,1.,2.,3.)))


if __name__=='__main__':unittest.main()
