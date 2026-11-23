import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import numpy as np
from native_depth_archive import read_depth


class NativeDepth(unittest.TestCase):
    def test_read_checks_depth_vote_consistency_and_exact_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'depth.bin';n=1024**2
            header=b'FSDEP001'+struct.pack('<2I16d',2,1024,512,512,420,0,0,500,*np.eye(3).ravel(),2.)
            depth=np.full(n,2.,dtype='<f4');votes=np.full(n,9,dtype='u1')
            depth[0]=np.nan;votes[0]=0
            body=b''.join(struct.pack('<d',pts)+depth.tobytes()+votes.tobytes() for pts in (900.04,1500.))
            path.write_bytes(header+body);raw,frames=read_depth(path)
            self.assertEqual([f[0] for f in frames],[900.04,1500.]);self.assertEqual(len(raw),len(header+body))
            path.write_bytes(header+body+b'extra')
            with self.assertRaises(ValueError):read_depth(path)
            damaged=bytearray(header+body);damaged[144+8+n*4]=1
            path.write_bytes(damaged)
            with self.assertRaises(ValueError):read_depth(path)

    @unittest.skipUnless(os.environ.get('RAY_SWEEP_ENGINE'),'set compiled engine for dense integration')
    def test_dense_engine_recovers_sphere_scale_and_preserves_pts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);block=root/'input.bin';n=1024*768
            with block.open('wb',buffering=8<<20) as stream:
                stream.write(b'FSWEEP02'+struct.pack('<6I',2,9,1024,768,1024,2))
                stream.write(struct.pack('<7d',512,512,420,0,0,500,80))
                stream.write(np.tile(np.eye(3,dtype='<f8'),(9,1,1)).tobytes())
                for index,pts in enumerate((900.04,1500.)):
                    stream.write(struct.pack('<d',pts))
                    for view in range(9):
                        stream.write(np.full(n,(2+index*.1)*(1+view*.1),dtype='<f4').tobytes())
                        stream.write(bytes([1])*n);stream.write(bytes([80,120,90])*n)
            out=root/'output'
            subprocess.run([os.environ['RAY_SWEEP_ENGINE'],str(block),str(out),'--dense-depth'],capture_output=True,check=True,timeout=180)
            _,frames=read_depth(out/'depth.bin')
            for index,(pts,depth,votes) in enumerate(frames):
                valid=np.isfinite(depth);self.assertGreater(int(valid.sum()),100000)
                self.assertTrue((votes[valid]==9).all())
                np.testing.assert_allclose(depth[valid],(2+index*.1)*1.2,rtol=1e-6)
            with block.open('ab') as stream:stream.write(b'extra')
            result=subprocess.run([os.environ['RAY_SWEEP_ENGINE'],str(block),str(root/'bad'),'--dense-depth'],capture_output=True,timeout=180)
            self.assertNotEqual(result.returncode,0)
