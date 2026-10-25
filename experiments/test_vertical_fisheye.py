import unittest
import numpy as np
from vertical_fisheye import unproject, fit_down, basis, project, sampling_map, refine_down


class VerticalGeometryTests(unittest.TestCase):
    def test_recovers_known_vertical_and_rectifies_unfitted_post(self):
        down=np.array([.15,.72,.67]);down/=np.linalg.norm(down)
        posts=[]
        for position in ([-.8,-.2,1.], [.7,-.3,1.3], [.2,-.5,1.1], [-.4,.1,1.5]):
            ray=np.array([position, np.array(position)+down*.22])
            ray/=np.linalg.norm(ray,axis=1)[:,None]
            radial=np.linalg.norm(ray[:,:2],axis=1)
            pixels=ray[:,:2]/radial[:,None]*(363*np.arctan2(radial,ray[:,2]))[:,None]+512
            posts.append(pixels)
        recovered,_=fit_down(posts[:3])
        np.testing.assert_allclose(recovered,down,atol=1e-10)
        heading=unproject(np.mean(posts,axis=1))
        refined=refine_down(posts[:3],recovered,heading)
        np.testing.assert_allclose(refined,down,atol=1e-8)
        projected=project(unproject(posts[3]),basis(refined,heading),1280,720,138,100)
        self.assertLess(abs(projected[1,0]-projected[0,0]),1e-7)

    def test_inverse_map_roundtrip_and_degenerate_evidence(self):
        down=np.array([.12,.8,.6]);frame=basis(down)
        mx,my=sampling_map(frame,96,54,110,8)
        self.assertTrue(np.isfinite(mx).all() and np.isfinite(my).all())
        y,x=np.mgrid[:54:7,:96:9]
        source=np.stack([mx[y,x],my[y,x]],axis=-1)
        coords=project(unproject(source),frame,96,54,110,8)
        np.testing.assert_allclose(coords,np.stack([x,y],axis=-1),atol=2e-5)
        with self.assertRaises(ValueError):fit_down([[[10,20],[10,20]],[[40,50],[50,60]]])
        with self.assertRaises(ValueError):fit_down([[[10,20],[20,30]]]*2)
