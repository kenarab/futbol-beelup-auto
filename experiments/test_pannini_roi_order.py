import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from pannini_roi_order import tile_jobs,sr_region,view_maps,raw_box
from wide_projection_review import plane,focal_for
from vertical_fisheye import unproject,basis


class OrderTests(unittest.TestCase):
    def test_identical_anchored_tiles_preserve_roi_and_reduce_work(self):
        source=np.random.default_rng(7).integers(0,255,(720,1280,3),dtype=np.uint8)
        reader=lambda b:source[b[1]:b[3],b[0]:b[2]]
        infer=lambda value:np.repeat(np.repeat(value,2,axis=0),2,axis=1)
        a,full=sr_region(1280,720,(0,0,1280,720),reader,infer,lambda:None)
        b,roi=sr_region(1280,720,(320,140,640,360),reader,infer,lambda:None)
        np.testing.assert_array_equal(a[280:1000,640:1920],b)
        self.assertEqual((full['tiles'],roi['tiles']),(15,6))
        self.assertTrue({job[0] for job in tile_jobs(1280,720,(320,140,640,360))}.issubset({job[0] for job in tile_jobs(1280,720,(0,0,1280,720))}))

    def test_map_composition_pixel_centers_and_raw_support(self):
        frame=basis(np.array([.1,.8,.6]));roi=(320,140,640,360)
        full=view_maps(frame,(0,0,1280,720));native=view_maps(frame,roi)
        for a,b in zip(full,native):np.testing.assert_allclose(a[140:500,320:960],b,atol=1e-5)
        mx,my=view_maps(frame,roi,2)
        rays=unproject(np.stack([mx[::71,::97],my[::71,::97]],axis=-1))
        projected=plane(rays@frame,1)*focal_for(1280,138,1)+[640,100]
        yy,xx=np.mgrid[:720:71,:1280:97]
        np.testing.assert_allclose(projected,np.stack([320+(xx+.5)/2-.5,140+(yy+.5)/2-.5],axis=-1),atol=2e-4)
        left,top,right,bottom=raw_box(mx,my)
        self.assertTrue(0<=left<right<=1024 and 0<=top<bottom<=1024)
        self.assertTrue(all(v%2==0 for v in (left,top,right,bottom)))
        np.testing.assert_allclose(((mx-left)*2+.5-.5)/2+left,mx,atol=1e-4)

    def test_sigterm_preserves_explicit_cancelled_checkpoint(self):
        temporary=Path.home()/'home.codex/tmp'
        with tempfile.TemporaryDirectory(dir=temporary,prefix='pannini-cancel-test-') as folder:
            progress=Path(folder)/'progress.json'
            program="""import sys,time,signal,numpy as np
from pathlib import Path
from pannini_roi_order import sr_region,check,Cancelled,stop_handler,atomic_json,complete
signal.signal(signal.SIGTERM,stop_handler)
p=Path(sys.argv[1]);atomic_json(p,dict(status='running'))
def reader(box):
 time.sleep(.2)
 return np.zeros((box[3]-box[1],box[2]-box[0],3),dtype=np.uint8)
try:
 if sys.argv[2]=='tiles':
  print('ready',flush=True)
  sr_region(1280,720,(0,0,1280,720),reader,lambda x:np.repeat(np.repeat(x,2,axis=0),2,axis=1),lambda:check(time.monotonic()+10))
 else:
  (p.parent/'last-output.png').write_bytes(b'completed output fixture')
  print('ready',flush=True)
  time.sleep(.2)
  complete({},lambda:check(time.monotonic()+10))
except Cancelled:
 atomic_json(p,dict(status='cancelled',outputs=[]))
"""
            for phase in ('tiles','finalizing'):
                env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parent))
                child=subprocess.Popen([sys.executable,'-B','-c',program,str(progress),phase],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
                try:
                    self.assertEqual(child.stdout.readline().strip(),'ready')
                    child.send_signal(signal.SIGTERM);_,error=child.communicate(timeout=5)
                    self.assertEqual(child.returncode,0,error)
                    self.assertEqual(__import__('json').loads(progress.read_text()),dict(status='cancelled',outputs=[]))
                finally:
                    if child.poll() is None:child.kill();child.communicate()
