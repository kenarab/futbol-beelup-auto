"""CPU viewing projection comparison with fixed provisional lens and gravity."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import numpy as np
from vertical_fisheye import unproject


def plane(rays, d):
    if d not in (0,1): raise ValueError('Only rectilinear d0 and basic Pannini d1')
    rays=np.asarray(rays,dtype=float)
    longitude=np.arctan2(rays[...,0],rays[...,2])
    horizontal=np.hypot(rays[...,0],rays[...,2])
    scale=(d+1)/(d+np.cos(longitude))
    return np.stack([scale*np.sin(longitude),scale*rays[...,1]/horizontal],axis=-1)


def inverse_plane(x,y,d):
    if d not in (0,1): raise ValueError('Only d0/d1 supported')
    longitude=np.arctan(x) if d==0 else 2*np.arctan(x/2)
    scale=(d+1)/(d+np.cos(longitude))
    return np.stack([np.sin(longitude),y/scale,np.cos(longitude)],axis=-1)


def focal_for(width,hfov,d):
    if width<1 or not 0<hfov<179:raise ValueError('Invalid viewport')
    half=np.radians(hfov/2)
    return width/(2*((d+1)*np.sin(half)/(d+np.cos(half))))


def pixels(rays,frame,width,hfov,cy,d):
    return plane(np.asarray(rays)@frame,d)*focal_for(width,hfov,d)+[width/2,cy]


def sampling_map(frame,width,height,hfov,cy,d,source_focal=363.):
    f=focal_for(width,hfov,d)
    yy,xx=np.mgrid[:height,:width]
    camera=inverse_plane((xx-width/2)/f,(yy-cy)/f,d)
    rays=camera@frame.T
    radial=np.linalg.norm(rays[...,:2],axis=-1)
    theta=np.arctan2(radial,rays[...,2])
    factor=np.divide(source_focal*theta,radial,out=np.full_like(radial,source_focal),where=radial>1e-12)
    source=rays[...,:2]*factor[...,None]+[512,512]
    return source[...,0].astype('float32'),source[...,1].astype('float32')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--geometry',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    tmp=(Path.home()/'home.codex/tmp').resolve()
    if any(Path(os.environ.get(k,'')).resolve()!=tmp for k in ('TMPDIR','TMP','TEMP')):
        parser.error('Use mandated temporary root')
    if tmp not in args.output.resolve().parents or args.output.exists():
        parser.error('Use a new output directory in task temporary root')
    import cv2
    cv2.setNumThreads(2)
    meta=json.loads(args.geometry.read_text());frame=np.array(meta['basis_columns'])
    if meta['config']['f_pixels']!=363.:parser.error('Pilot fixes focal363')
    source=cv2.imread(str(args.source))
    if source is None or source.shape[:2]!=(1024,1024):parser.error('Expected1024x1024 source')
    args.output.mkdir();started=time.perf_counter();views=[]
    configs=[dict(name='pannini-wide',frame=frame,width=1280,height=720,hfov=138.,cy=100.,d=1)]
    posts=meta['config']['posts']
    for side in ('left','right'):
        group=[p for p in posts if p['name'].startswith(side)]
        target=unproject(np.array([p['endpoints'] for p in group]).reshape(-1,2)).mean(axis=0)
        local=target@frame;angle=np.arctan2(local[0],local[2])
        right=frame[:,0]*np.cos(angle)-frame[:,2]*np.sin(angle)
        forward=frame[:,0]*np.sin(angle)+frame[:,2]*np.cos(angle)
        rotated=np.column_stack([right,frame[:,1],forward])
        cy=360-focal_for(1280,70,0)*plane(target@rotated,0)[1]
        configs.append(dict(name=side+'-perspective',frame=rotated,width=1280,height=720,hfov=70.,cy=float(cy),d=0))
    for config in configs:
        frame=config['frame'];w,h,hfov,cy,d=[config[k] for k in ('width','height','hfov','cy','d')]
        mx,my=sampling_map(frame,w,h,hfov,cy,d)
        remap_start=time.perf_counter()
        image=cv2.remap(source,mx,my,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
        remap_seconds=time.perf_counter()-remap_start
        cv2.imwrite(str(args.output/(config['name']+'.png')),image)
        measured=[]
        for post in posts:
            rays=unproject(post['endpoints']);points=pixels(rays,frame,w,hfov,cy,d)
            dx,dy=points[1]-points[0]
            measured.append(dict(name=post['name'],points=points.tolist(),height_px=float(np.linalg.norm(points[1]-points[0])),
                tilt_degrees=float(np.degrees(np.arctan2(abs(dx),abs(dy)))),
                visible=bool(((points>=[0,0])&(points<[w,h])).all() and ((rays@frame)[:,2]>0).all())))
        goals=[]
        for side in ('left','right'):
            selected=[p for p in measured if p['name'].startswith(side)]
            width=float(np.linalg.norm(np.array(selected[0]['points'][0])-selected[1]['points'][0]))
            height=float(np.mean([p['height_px'] for p in selected]))
            goals.append(dict(side=side,all_endpoints_visible=all(p['visible'] for p in selected),crossbar_endpoint_chord_px=width,
                mean_post_endpoint_chord_px=height,apparent_chord_ratio=width/height))
        views.append(dict(**{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in config.items()},
            posts=measured,goals=goals,remap_cpu_seconds=remap_seconds,threshold_black_fraction=float((image.max(axis=2)<=2).mean())))
    result=dict(source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),geometry_sha256=hashlib.sha256(args.geometry.read_bytes()).hexdigest(),
        geometry_input=str(args.geometry),source_focal=363.,views=views,elapsed_seconds=time.perf_counter()-started,
        device='cpu',opencv=cv2.__version__,interpolation='INTER_LANCZOS4',limitation='Provisional fixed lens; image chord ratios are not physical goal dimensions; fixed views, no ball tracking.')
    (args.output/'projection-review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(seconds=result['elapsed_seconds'],views=[dict(name=v['name'],goals=v['goals']) for v in views])))


if __name__=='__main__':main()
