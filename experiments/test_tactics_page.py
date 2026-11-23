"""Bounded binary/source-time regressions, no models or source media."""
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
from prepare_tactics import shirt
from tactics_page import validate_binary


def fixture():
    data = bytearray(b'TACTOUT1'+struct.pack('<I5f',1800,27.,14.,7.,2.5,2.))
    for k in range(1800):
        data.extend(struct.pack('<ddII16f',900.04+k/2,k/2,1,0,
                                1.,10.,7.,0.,0.,0.,0.,0., *([0.]*8)))
        data.extend(struct.pack('<II6f',1,1,10.,7.,0.,0.,.9,.9))
    return data


class TacticsTests(unittest.TestCase):
    def validate(self, data):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'tactics.bin';path.write_bytes(data)
            return validate_binary(path)

    def test_complete_ordered_source_mapping(self):
        result=self.validate(fixture())
        self.assertEqual(result['frames'],1800)
        self.assertEqual(result['full_5v5'],0)
        self.assertEqual(result['known'],1800)
        self.assertAlmostEqual(result['max_source_gap_seconds'],.5)

    def test_reject_truncated_trailing_or_reversed_source_time(self):
        data=fixture()
        for invalid in (data[:-1],data+b'X'):
            with self.assertRaises((ValueError,struct.error)):
                self.validate(invalid)
        # Frame stride120 = header88+one32byte player. Second source timestamp.
        struct.pack_into('<d',data,32+120,900.01)
        with self.assertRaises(ValueError):self.validate(data)

    def test_count_gate_cannot_be_claimed_from_one_player(self):
        data=fixture();struct.pack_into('<I',data,32+20,1)
        with self.assertRaises(ValueError):self.validate(data)

    def test_black_white_and_turf_color_evidence(self):
        box=(0,0,20,30)
        self.assertEqual(shirt(np.zeros((30,20,3),np.uint8),box)[1],1.)
        self.assertEqual(shirt(np.full((30,20,3),255,np.uint8),box)[0],1.)
        green=np.zeros((30,20,3),np.uint8);green[:]=(50,110,50)
        self.assertEqual(shirt(green,box),(0.,0.,0.,0.))


if __name__=='__main__':unittest.main()
