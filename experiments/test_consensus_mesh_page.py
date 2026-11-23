"""Offline interchange rejection checks, without model dependencies or source media."""
import struct
import tempfile
from pathlib import Path
import unittest

import numpy as np
from consensus_mesh_page import inspect_chunk


class MeshInterchangeTests(unittest.TestCase):
    def block(self):
        header=b'MSHSEQ01'+struct.pack('<3Id9d',4,65536,256,1.,1.,0.,0.,0.,1.,0.,0.,0.,1.)
        positions=np.zeros((65536,3),dtype='<f4')
        positions[:4]=[[0,0,1],[1,0,1],[0,1,2],[1,1,2]]
        return header+b''.join(struct.pack('<dI',938+i*.04,6)+positions.tobytes()+struct.pack('<6H',0,1,2,1,3,2)for i in range(4))

    def inspect(self,data):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'mesh.bin';p.write_bytes(data);return inspect_chunk(p)

    def test_reject_truncation_and_trailing_bytes(self):
        data=self.block()
        self.assertEqual(len(self.inspect(data)['frames']),4)
        for bad in (data[:-1],data+b'X'):
            with self.assertRaises(ValueError):self.inspect(bad)

    def test_nonfinite_position_cannot_reach_webgl(self):
        data=bytearray(self.block());struct.pack_into('<f',data,112,float('nan'))
        with self.assertRaisesRegex(ValueError,'coordinates'):self.inspect(data)

    def test_excessive_face_count_is_rejected_before_allocation(self):
        data=bytearray(self.block());struct.pack_into('<I',data,108,0xffffffff)
        with self.assertRaisesRegex(ValueError,'Frame header'):self.inspect(data)


if __name__=='__main__':unittest.main()
