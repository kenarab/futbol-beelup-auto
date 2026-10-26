import unittest
import numpy as np
from wide_projection_review import plane,inverse_plane,sampling_map
from vertical_fisheye import sampling_map as rectilinear_map,basis


class ProjectionTests(unittest.TestCase):
    def test_ray_roundtrip_and_rectilinear_equivalence(self):
        longitude=np.radians(np.array([-69,-35,0,35,69]))
        rays=np.stack([np.sin(longitude),np.array([.2,-.1,.5,.3,-.2]),np.cos(longitude)],axis=-1)
        for d in (0,1):
            coords=plane(rays,d);restored=inverse_plane(coords[:,0],coords[:,1],d)
            np.testing.assert_allclose(restored/np.linalg.norm(restored,axis=1)[:,None],rays/np.linalg.norm(rays,axis=1)[:,None],atol=1e-12)
        frame=basis(np.array([.1,.8,.6]))
        tested=sampling_map(frame,128,72,138,10,0);expected=rectilinear_map(frame,128,72,138,10)
        np.testing.assert_allclose(tested,expected,atol=1e-4)
        self.assertTrue(np.isfinite(tested).all())

    def test_ideal_verticals_and_horizontal_compression(self):
        longitude=np.radians(65)
        ray=np.array([[np.sin(longitude),y,np.cos(longitude)] for y in (-.5,0,.5,1.)])
        coords=plane(ray,1)
        np.testing.assert_allclose(coords[:,0],coords[0,0],atol=1e-12)
        self.assertLess(abs(coords[0,0]),abs(plane(ray,0)[0,0]))
        with self.assertRaises(ValueError):plane(ray,2)
