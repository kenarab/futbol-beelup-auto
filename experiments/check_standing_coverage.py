"""CPU-only framing check for fixed-camera standing-body sample points; no inference."""
import argparse
import json
from pathlib import Path
import numpy as np
from scene3d_probe import rotation,fisheye_project

VIEWS=[(0,-40),(-60,-22),(60,-22),(0,0),(-40,25),(40,25)]


def view_matrix(scene,yaw,pitch):
    forward=rotation(scene['lens']['view_basis_columns'],yaw,pitch)[:,2]
    up=np.array(scene['world_to_source_camera'])@np.array([0.,0.,1.])
    right=np.cross(forward,up);right/=np.linalg.norm(right)
    result=np.column_stack((right,np.cross(forward,right),forward))
    if not np.allclose(result.T@result,np.eye(3),atol=1e-6)or np.linalg.det(result)<.999:raise ValueError('Invalid leveled rotation')
    return result


def check(scene):
    c=np.array(scene['camera_world']);pose=np.array(scene['world_to_source_camera']);lens=scene['lens'];g=scene['goals']
    grid=np.array([(x,y,0.)for x in np.arange(-.5,g['L']+.50001,.25)for y in np.arange(-.5,g['W']+.50001,.25)])
    offsets=np.array([[0,0,0],[0,0,.95],[0,0,1.9],[-.4,0,.95],[.4,0,.95],[0,-.4,.95],[0,.4,.95]])
    rays=(grid[:,None,:]+offsets[None,:,:]-c)@pose.T
    sx,sy,theta=fisheye_project(rays,lens['params']);source=((sx>=.5)&(sx<1023.5)&(sy>=.5)&(sy<1023.5)&(np.hypot(sx-lens['params']['cx'],sy-lens['params']['cy'])<lens['circle_radius']-2)&(theta<np.deg2rad(92))).all(axis=1)
    coverage=[];f=512/np.tan(np.deg2rad(40))
    for yaw,pitch in VIEWS:
        r=view_matrix(scene,yaw,pitch);q=rays@r
        u=q[...,0]/q[...,2]*f+512;v=q[...,1]/q[...,2]*f+384
        coverage.append(((q[...,2]>0)&(u>=16)&(u<1008)&(v>=16)&(v<752)).all(axis=1))
    covered=np.any(coverage,axis=0)
    return {'views':VIEWS,'view_rotations':[view_matrix(scene,*v).tolist()for v in VIEWS],'world_up_leveled':True,'grid_step_m':.25,'margin_m':.5,'body_height_m':1.9,'torso_half_width_m':.4,'view_pixel_margin':16,
            'total_positions':len(grid),'source_full_positions':int(source.sum()),'source_partial_positions':int((~source).sum()),'covered_source_full_positions':int((source&covered).sum()),
            'uncovered_source_full_positions':grid[source&~covered].tolist(),'scope':'sampled points under approximate calibration; not continuous/anatomical accuracy guarantee'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scene',type=Path);a=p.parse_args();r=check(json.loads(a.scene.read_text()));print(json.dumps(r,indent=2));raise SystemExit(bool(r['uncovered_source_full_positions']))
