"""CPU-only leveled rectilinear review from measured fisheye goalpost rays.

No physical calibration or automatic goalpost detection is implied.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import numpy as np


def unproject(points, focal=363., center=(512., 512.)):
    xy = np.asarray(points, dtype=float) - center
    radius = np.linalg.norm(xy, axis=-1)
    theta = radius / focal
    scale = np.divide(np.sin(theta), radius, out=np.full_like(radius, 1/focal), where=radius > 1e-12)
    return np.concatenate([xy * scale[..., None], np.cos(theta)[..., None]], axis=-1)


def fit_down(posts, focal=363., center=(512., 512.)):
    posts = np.asarray(posts, dtype=float)
    if posts.ndim != 3 or posts.shape[1:] != (2, 2) or len(posts) < 2 or not np.isfinite(posts).all():
        raise ValueError('Need at least two finite, independently measured posts')
    rays = unproject(posts, focal, center)
    normals = np.cross(rays[:, 0], rays[:, 1])
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths < 1e-8):
        raise ValueError('Degenerate post endpoints')
    normals /= lengths[:, None]
    _, singular, vh = np.linalg.svd(normals, full_matrices=True)
    if singular[1] < singular[0] * 1e-4:
        raise ValueError('Post planes do not independently constrain vertical')
    down = vh[-1]
    if down[1] < 0: down = -down
    return down, np.degrees(np.arcsin(np.clip(normals @ down, -1, 1)))


def basis(down, heading_rays=None):
    down = np.asarray(down, dtype=float)
    down = down / np.linalg.norm(down)
    if heading_rays is None:
        forward = np.array([0., 0., 1.]) - down * down[2]
    else:
        horizontal = heading_rays - np.outer(heading_rays @ down, down)
        lengths = np.linalg.norm(horizontal, axis=1)
        if np.any(lengths < 1e-8): raise ValueError('Heading parallel to vertical')
        forward = (horizontal / lengths[:, None]).mean(axis=0)
    if np.linalg.norm(forward) < 1e-8:
        raise ValueError('Vertical is parallel to optical axis')
    forward /= np.linalg.norm(forward)
    right = np.cross(down, forward)
    return np.column_stack([right, down, forward])


def project(rays, frame, width, height, hfov, cy):
    camera = np.asarray(rays) @ frame
    focal = width / (2 * np.tan(np.radians(hfov)/2))
    return camera[..., :2] / camera[..., 2, None] * focal + [width/2, cy]


def refine_down(posts, initial, heading_rays, hfov=138.):
    """Minimize signed endpoint tilt, not ray-plane distance at wide edges."""
    rays=unproject(posts)
    tangent=basis(initial)[:,[0,2]]
    def evaluate(params):
        down=initial+tangent @ params;down/=np.linalg.norm(down)
        frame=basis(down,heading_rays)
        pts=project(rays,frame,1280,720,hfov,0)
        delta=pts[:,1]-pts[:,0]
        return np.arctan(delta[:,0]/delta[:,1]),down
    params=np.zeros(2)
    for _ in range(15):
        residual,_=evaluate(params)
        jac=np.column_stack([(evaluate(params+np.eye(2)[i]*1e-5)[0]-residual)/1e-5 for i in range(2)])
        step=np.linalg.lstsq(jac,-residual,rcond=None)[0]
        if np.linalg.norm(step)<1e-10:break
        for scale in (1.,.5,.25,.125,.0625):
            candidate=params+scale*step
            if np.linalg.norm(evaluate(candidate)[0]) < np.linalg.norm(residual):
                params=candidate;break
        else:break
    return evaluate(params)[1]


def sampling_map(frame, width, height, hfov, cy, focal=363., center=(512.,512.)):
    if not 0 < hfov < 179 or width < 1 or height < 1 or focal <= 0:
        raise ValueError('Invalid projection parameters')
    fx = width / (2*np.tan(np.radians(hfov)/2))
    y, x = np.mgrid[:height, :width]
    camera = np.stack([(x-width/2)/fx, (y-cy)/fx, np.ones_like(x)], axis=-1)
    rays = camera @ frame.T
    radial = np.linalg.norm(rays[..., :2], axis=-1)
    theta = np.arctan2(radial, rays[..., 2])
    scale = np.divide(focal*theta, radial, out=np.full_like(radial, focal), where=radial > 1e-12)
    source = rays[..., :2]*scale[..., None]+center
    return source[...,0].astype('float32'), source[...,1].astype('float32')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    tmp=(Path.home()/'home.codex/tmp').resolve()
    if any(Path(os.environ.get(k,'')).resolve()!=tmp for k in ('TMPDIR','TMP','TEMP')):
        parser.error('Use mandated temporary root')
    if tmp not in args.output.resolve().parents or args.output.exists():
        parser.error('Choose a new output directory in the task temporary root')
    import cv2
    cv2.setNumThreads(2)
    config=json.loads(args.config.read_text())
    source=cv2.imread(str(args.source));started=time.perf_counter()
    if source is None or source.shape[:2]!=(1024,1024):parser.error('Expected1024x1024 source')
    posts=config['posts'];focal=config.get('f_pixels',363.)
    down,residual=fit_down([p['endpoints'] for p in posts if p['role']=='fit'],focal)
    heading=unproject(config['heading_pixels'],focal) if 'heading_pixels' in config else None
    if config.get('refine_endpoint_tilt'):
        if focal != 363.:parser.error('Endpoint refinement currently fixes focal363')
        down=refine_down([p['endpoints'] for p in posts if p['role']=='fit'],down,heading)
    frame=basis(down,heading)
    args.output.mkdir()
    measurements=[]
    overlay=source.copy()
    for i,p in enumerate(posts):
        endpoints=np.array(p['endpoints']);color=(30,220,255) if p['role']=='fit' else (255,220,30)
        cv2.line(overlay,tuple(np.rint(endpoints[0]).astype(int)),tuple(np.rint(endpoints[1]).astype(int)),color,2)
        cv2.putText(overlay,str(i+1),tuple(np.rint(endpoints.mean(axis=0)).astype(int)),cv2.FONT_HERSHEY_SIMPLEX,.55,color,1)
    cv2.imwrite(str(args.output/'post-points.png'),overlay)
    views=[]
    for view in config['views']:
        width,height,hfov,cy=[view[k] for k in ('width','height','hfov','cy')]
        mx,my=sampling_map(frame,width,height,hfov,cy,focal)
        before=time.perf_counter()
        output=cv2.remap(source,mx,my,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
        elapsed=time.perf_counter()-before
        cv2.imwrite(str(args.output/(view['name']+'.png')),output)
        for p in posts:
            coords=project(unproject(p['endpoints'],focal),frame,width,height,hfov,cy)
            dx,dy=coords[1]-coords[0]
            angle=float(np.degrees(np.arctan2(abs(dx),abs(dy))))
            measurements.append(dict(view=view['name'],post=p['name'],role=p['role'],pixels=coords.tolist(),tilt_degrees=angle,
                endpoints_visible=bool(((coords>=[0,0])&(coords<[width,height])).all())))
        views.append(dict(view,remap_cpu_seconds=elapsed,invalid_source_fraction=float(((mx<0)|(my<0)|(mx>=1024)|(my>=1024)).mean())))
    result=dict(source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),config=config,
                down=down.tolist(),basis_columns=frame.tolist(),initial_plane_fit_residual_degrees=residual.tolist(),
                measurements=measurements,views=views,opencv=cv2.__version__,device='cpu',
                elapsed_seconds=time.perf_counter()-started,interpolation='OpenCV INTER_LANCZOS4',
                limitation='Endpoint fit only, lens fixed and uncalibrated; held-out residuals are approximate manual measurements.')
    (args.output/'geometry.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(down=result['down'],measurements=measurements,seconds=result['elapsed_seconds'])))


if __name__=='__main__':main()
