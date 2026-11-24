import unittest
import struct
import tempfile
from pathlib import Path
import numpy as np
from standing_flow_adapter import propagate,check_sampling
from standing_ball_pilot import source_checked_subset


class TemporalEvidenceTests(unittest.TestCase):
    def test_reversible_motion_moves_sample_without_a_stale_cutout(self):
        forward=np.zeros((512,512,2),np.float32);forward[:,:,0]=2
        backward=-forward;points=np.array([[30,40],[40,50],[50,60]],np.float32)
        moved,fraction=propagate(points,0,1,[forward],[backward],np.ones(3,bool))
        np.testing.assert_allclose(moved,points+[2,0]);self.assertEqual(fraction,1)

    def test_disagreeing_motion_is_not_confirmed(self):
        field=np.zeros((512,512,2),np.float32);field[:,:,0]=2
        _,fraction=propagate(np.array([[30,40],[40,50],[50,60]],np.float32),0,1,[field],[field],np.ones(3,bool));self.assertEqual(fraction,0)

    def test_sparse_diagnostic_frames_cannot_be_treated_as_consecutive_rgb(self):
        with self.assertRaises(ValueError):check_sampling([{'presentation':450},{'presentation':780}])

    def test_unverified_ball_candidates_are_not_published_as_observations(self):
        with tempfile.TemporaryDirectory()as folder:
            source=Path(folder)/'source.bin';out=Path(folder)/'public.bin';source.write_bytes(b'BALLUV01'+struct.pack('<I',60)+b''.join(struct.pack('<IddffI',i,1344+i/5,444+i/5,300,200,2)for i in range(60)));source_checked_subset(source,out);data=out.read_bytes();visible=[i for i in range(60)if struct.unpack_from('<I',data,12+i*32+28)[0]];self.assertEqual(visible,list(range(30,38)));self.assertNotIn(48,visible)


if __name__=='__main__':unittest.main()
