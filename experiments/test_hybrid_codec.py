import struct
import unittest
import numpy as np
from hybrid_codec import validate

def fixture():
    nf,nv,nt,na=75,30,10,10
    header=b'FHACTOR1'+struct.pack('<4I6d',nf,nv,nt,na,-1,-1,0,.0001,.0001,.0001)
    faces=np.arange(nv,dtype='<u2').tobytes();owners=np.repeat(np.arange(na,dtype='u1'),3).tobytes()
    frames=[]
    for i in range(nf):
        delta=np.full((nv,3),1000 if i==0 else 1,dtype='<u2')
        frames.append(struct.pack('<d',1500+i*.04)+delta.tobytes()+bytes(nv)+struct.pack('<B3f',1,0,0,.11))
    return header+faces+owners+b''.join(frames)

class ActorCodec(unittest.TestCase):
    def test_native_motion_roundtrip_and_player_ownership(self):
        result=validate(fixture());self.assertEqual(result['vertices_per_actor'],[3]*10)
        self.assertEqual(result['frames'],75);self.assertEqual(result['ball_visible_frames'],75)

    def test_rejects_truncation_trailing_and_cross_player_faces(self):
        raw=fixture()
        for bad in (raw[:-1],raw+b'x'):
            with self.assertRaises(ValueError):validate(bad)
        bad=bytearray(raw);struct.pack_into('<H',bad,72+4,3)
        with self.assertRaisesRegex(ValueError,'ownership'):validate(bad)

    def test_rejects_bad_timestamps_and_ball_flags(self):
        raw=bytearray(fixture());frame=72+10*6+30;stride=21+30*7
        struct.pack_into('<d',raw,frame+stride,1499.)
        with self.assertRaisesRegex(ValueError,'timestamp'):validate(raw)
        raw=bytearray(fixture());raw[frame+8+30*7]=7
        with self.assertRaisesRegex(ValueError,'ball'):validate(raw)
