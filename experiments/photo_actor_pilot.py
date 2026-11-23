"""FE-004: photo background, sparse3D actors; CPU adapter, no new inference."""
from __future__ import annotations
import argparse
import gzip
import json
from pathlib import Path
import re
import resource
import struct
import subprocess
import time

import cv2
import numpy as np
from native_depth_archive import read_depth
from optical_sweep import digest

# Analyst annotations at source1500, not detector/identity/owner ground truth.
ACTORS=[((155,217,190,277),(174,268)),((313,248,370,351),(335,345)),
        ((500,166,540,216),(515,210)),((548,249,604,339),(568,329)),
        ((657,220,695,282),(677,271)),((745,347,806,419),(766,410)),
        ((811,327,850,382),(834,369)),((795,403,856,471),(813,460)),
        ((427,369,492,490),(447,478)),((491,428,561,542),(503,529))]
GW,GH=12,24

def save(path,bgr):
    ok,encoded=cv2.imencode(path.suffix,bgr)
    if not ok:raise RuntimeError('Image encoding failed')
    with path.open('xb',buffering=1<<20) as f:f.write(encoded.tobytes())

def mask_actors(frame):
    labels=np.zeros((1024,1024),np.uint8)
    for index,(box,_) in enumerate(ACTORS):
        x0,y0,x1,y1=box;pad=4;xx=max(0,x0-pad);yy=max(0,y0-pad)
        crop=frame[yy:min(1024,y1+pad),xx:min(1024,x1+pad)]
        mask=np.zeros(crop.shape[:2],np.uint8)
        bg=np.zeros((1,65),np.float64);fg=np.zeros((1,65),np.float64)
        cv2.grabCut(crop,mask,(x0-xx,y0-yy,x1-x0,y1-y0),bg,fg,5,cv2.GC_INIT_WITH_RECT)
        if index in (0,2):
            polygon={0:[(169,231),(175,232),(177,240),(182,241),(185,253),(181,261),(181,267),(177,271),(174,261),(170,268),(167,272),(164,270),(167,258),(163,253),(160,253),(160,246),(166,239),(166,234)],
                     2:[(524,170),(529,172),(528,178),(534,182),(533,187),(527,185),(526,194),(526,202),(522,205),(519,212),(514,211),(516,204),(519,195),(519,188),(515,186),(516,181),(522,179)]}[index]
            cv2.fillPoly(mask,[np.array(polygon,np.int32)-[xx,yy]],cv2.GC_FGD)
            cv2.grabCut(crop,mask,None,bg,fg,5,cv2.GC_INIT_WITH_MASK)
        foreground=(mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD)
        # Keep dark jerseys: hue alone cannot separate black kit from dim grass.
        target=labels[yy:yy+crop.shape[0],xx:xx+crop.shape[1]];target[foreground]=index+1
    return labels

def run(video,inputs,archive,fit,engine,out):
    begin=time.monotonic();approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong output root')
    out.mkdir(parents=True,exist_ok=False);package=out/'package';package.mkdir()
    command=['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-threads','2','-ss','1500','-copyts','-i',str(video),
             '-frames:v','75','-an','-sn','-dn','-vf','showinfo','-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    decoded=subprocess.run(command,check=True,capture_output=True,timeout=180)
    if len(decoded.stdout)!=75*1024*1024*3:raise ValueError('Native clip incomplete')
    log=decoded.stderr.decode(errors='replace');(out/'decode.log').write_text(log)
    tb=re.search(r'config in time_base:\s*(\d+)/(\d+)',log)
    if not tb:raise ValueError('Missing time base')
    pts=[int(v)*int(tb[1])/int(tb[2]) for v in re.findall(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:',log)][:75]
    if len(pts)!=75 or abs(pts[0]-1500)>.02 or min(np.diff(pts))<=0 or max(np.diff(pts))>1.:raise ValueError('PTS order/anchor/span mismatch')
    source=np.frombuffer(decoded.stdout,np.uint8).reshape(75,1024,1024,3)
    anchor_bgr=cv2.cvtColor(source[0],cv2.COLOR_RGB2BGR)
    original=cv2.imread(str(inputs/'frame-1500.png'))
    if not np.array_equal(anchor_bgr,original):raise ValueError('GPU anchor and native first frame differ')
    labels=mask_actors(original);save(out/'labels.png',cv2.applyColorMap(labels*20,cv2.COLORMAP_TURBO))
    source_files=sorted(inputs.glob('frame-*.png'))
    background=np.median(np.stack([cv2.imread(str(p)) for p in source_files]),axis=0).astype('u1')
    remove=np.zeros((1024,1024),np.uint8)
    for (x0,y0,x1,y1),_ in ACTORS:remove[y0:y1,x0:x1]=255
    hsv=cv2.cvtColor(background,cv2.COLOR_BGR2HSV)
    for x0,y0,x1,y1 in ((83,201,185,310),(883,395,970,544)):
        roi=remove[y0:y1,x0:x1];roi[(hsv[y0:y1,x0:x1,1]<85)&(hsv[y0:y1,x0:x1,2]>125)]=255
    remove=cv2.dilate(remove,np.ones((3,3),np.uint8))
    background=cv2.inpaint(background,remove,3,cv2.INPAINT_TELEA)
    save(package/'background.jpg',background);save(out/'source.jpg',original)
    cut=original.copy();cut[labels==0]=[45,50,45];save(out/'actors.jpg',cut)
    _,depths=read_depth(archive/'engine/depth.bin');depth=next(d for t,d,_ in depths if t==1500.)
    lens=json.loads((inputs/'lens.json').read_text());p=lens['params'];f=json.loads(fit.read_text());q=f['variants'][f['selected']]['params']
    pose=cv2.Rodrigues(np.array([q[k] for k in ('rx','ry','rz')]))[0]
    site_uv=[]
    for (x0,y0,x1,y1),_ in ACTORS:
        for y in range(GH):
            for x in range(GW):site_uv.append((x0+(x1-x0)*(x+.5)/GW,y0+(y1-y0)*(y+.5)/GH))
    sample_uv=np.array(site_uv+[foot for _,foot in ACTORS]+[(372.,325.)],np.float32)
    anchor_gray=cv2.resize(cv2.cvtColor(original,cv2.COLOR_BGR2GRAY),(512,512),interpolation=cv2.INTER_AREA)
    flow_model=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    ball_visibility=[];ball_state=np.array([372.,325.]);ball_velocity=np.zeros(2);ball_area=35.;block=out/'hybrid-input.bin'
    with block.open('xb',buffering=8<<20) as stream:
        stream.write(b'FHYBR001'+struct.pack('<6Id',75,GW,GH,10,720,540,25.))
        stream.write(struct.pack('<6d',*(p[k] for k in ('cx','cy','f','k1','k2')),lens['circle_radius']))
        stream.write(struct.pack('<3d',*(q[k] for k in ('Cx','Cy','Cz'))))
        stream.write(np.asarray(pose.T,dtype='<f8').tobytes());stream.write(np.asarray(lens['view_basis_columns'],dtype='<f8').T.tobytes())
        stream.write(struct.pack('<5d',*(q[k] for k in ('L','W','g','goal_w','goal_h'))))
        for box,foot in ACTORS:stream.write(struct.pack('<6d',*box,*foot))
        stream.write(depth.astype('<f4').tobytes());stream.write(labels.tobytes());stream.write(cv2.cvtColor(background,cv2.COLOR_BGR2RGB).tobytes())
        for index,rgb in enumerate(source):
            gray=cv2.resize(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),(512,512),interpolation=cv2.INTER_AREA)
            flow=np.zeros((512,512,2),np.float32) if index==0 else flow_model.calc(anchor_gray,gray,None)
            moved=sample_uv+2*cv2.remap(flow,(sample_uv[:,0]/2).reshape(-1,1),(sample_uv[:,1]/2).reshape(-1,1),cv2.INTER_LINEAR).reshape(-1,2)
            colors=cv2.remap(rgb,moved[:-11,0].reshape(-1,1),moved[:-11,1].reshape(-1,1),cv2.INTER_LINEAR).reshape(-1,3)
            ball=ball_state+ball_velocity;x,y=np.rint(ball).astype(int);visible=0;radius=30
            if radius<x<1024-radius and radius<y<1024-radius:
                patch=rgb[y-radius:y+radius+1,x-radius:x+radius+1]
                bright=((patch.min(axis=2)>145)&(patch.max(axis=2)-patch.min(axis=2)<65)).astype('u1')
                count,_,stats,centroids=cv2.connectedComponentsWithStats(bright)
                candidates=[]
                for k in range(1,count):
                    area=stats[k,cv2.CC_STAT_AREA];cw=stats[k,cv2.CC_STAT_WIDTH];ch=stats[k,cv2.CC_STAT_HEIGHT]
                    distance=np.linalg.norm(centroids[k]-[radius,radius])
                    if 4<=area<=180 and .4<cw/max(ch,1)<2.5 and distance<25:
                        candidates.append((distance+8*abs(np.log(area/max(ball_area,1))),centroids[k],area))
                if candidates:
                    score,center,area=min(candidates,key=lambda item:item[0])
                    if score<35:
                        ball=np.array([x-radius,y-radius])+center;visible=1
                        ball_velocity=.5*ball_velocity+.5*(ball-ball_state);ball_state=ball;ball_area=.8*ball_area+.2*area
            if not visible:ball_state=ball;ball_velocity*=.8
            ball_visibility.append(visible)
            stream.write(struct.pack('<d',pts[index]))
            for foot in moved[-11:-1]:stream.write(struct.pack('<2d',*foot))
            stream.write(struct.pack('<2dB',*ball,visible))
            records=np.empty(len(site_uv),dtype=[('uv','<f8',(2,)),('rgb','u1',(3,))]);records['uv']=moved[:-11];records['rgb']=colors
            stream.write(records.tobytes())
    before=time.monotonic();subprocess.run([str(engine),'--hybrid',str(block),str(out/'engine')],check=True,capture_output=True,timeout=300)
    engine_seconds=time.monotonic()-before;scene=json.loads((out/'engine/scene.json').read_text())
    if scene['quantization_max_error_m']>.001:raise ValueError('Quantization exceeds1mm bound')
    raw=(out/'engine/actors.bin').read_bytes();packed=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(packed)!=raw:raise ValueError('Actor codec roundtrip failed')
    with (package/'actors.bin.gz').open('xb',buffering=1<<20) as stream:stream.write(packed)
    scene.update(camera={'lens':lens,'world_to_source_camera':pose.tolist(),'world_position':[q[k] for k in ('Cx','Cy','Cz')]},
                 background_file='background.jpg',actors_file='actors.bin.gz',source_pts=pts,fps_presentation=25,
                 actor_annotations=ACTORS,annotation_author='agent, provisional; not owner/detector labels',
                 mask_annotations='GrabCut rectangles plus two analyst foreground polygons for distant players0and2; not validated automatic segmentation',
                 motion='One existing1500s neural shape; sparse DIS correspondences at native RGB frames, no new3D inference',
                 surface_model='Upright visible actor plane anchored to calibrated feet, with at most15cm existing neural depth relief; no closed-body reconstruction',
                 goal_radius_m=.035,ball_radius_m=.11,ball_height='Grounded assumption, no measured flight height',
                 photo_removal='Median+inpainting viewing layer; synthesized, originals preserved',
                 video_camera='0.35m lateral sine,0.15m backward; target12m along initial view',
                 projection='Pannini d1, horizontal136degrees; photographic background reprojected with the same rays',
                 source_gpu_metrics_sha256=digest(archive.parent/'gpu-moge-37434351-20261122/pilot-run-02/pilot-metrics.json'))
    (package/'scene.json').write_text(json.dumps(scene,indent=2)+'\n')
    target=package/'preview.mp4'
    expression='+'.join(f'eq(N,{index})*{round((t-pts[0])*90000)}' for index,t in enumerate(pts))
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','720x540','-r','25','-i',str(out/'engine/preview.rgb'),
                    '-an','-vf',f"settb=1/90000,setpts='{expression}'",'-enc_time_base','1/90000','-fps_mode','passthrough',
                    '-c:v','libx264','-threads','2','-preset','fast','-crf','24','-pix_fmt','yuv420p','-video_track_timescale','90000','-movflags','+faststart',str(target)],check=True,capture_output=True,timeout=120)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames,duration,width,height','-of','json',str(target)]))['streams'][0]
    if probe['nb_read_frames']!='75' or abs(float(probe['duration'])-(pts[-1]-pts[0]+.04))>.02:raise ValueError('Viewing export changed frame count/duration')
    total=sum(p.stat().st_size for p in package.iterdir())
    dynamic=len(packed)+target.stat().st_size;projected=(total-dynamic)+dynamic*300
    stats={'status':'completed','engine_seconds':engine_seconds,'wall_seconds':time.monotonic()-begin,
           'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'scene':scene,
           'actor_data_raw_bytes':len(raw),'actor_data_gzip_bytes':len(packed),'preview_bytes':target.stat().st_size,'total_package_bytes':total,
           'nominal900s_projection_bytes':projected,'within500MB_projection':projected<=500000000,
           'projection_limit':'Only3s; topology/color/motion/bitrate variation and full-duration stability unverified',
           'source_cadence':{'max_timestamp_step':float(max(np.diff(pts))),'note':'Native0.2s timestamp jump preserved; no claim about missing source images'},
           'probe':probe,'ball_visible_frames':sum(ball_visibility),'engine_sha256':digest(engine),
           'code_sha256':{p.name:digest(p) for p in (Path(__file__),Path(__file__).with_name('ray_hybrid.rs'))},
           'process_io':Path('/proc/self/io').read_text(),'files':[{'name':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in package.iterdir()]}
    (out/'summary.json').write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps({k:v for k,v in stats.items() if k not in ('scene','files','process_io')}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('video','inputs','archive','fit','engine','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();cv2.setNumThreads(2);cv2.setRNGSeed(0);run(a.video,a.inputs,a.archive,a.fit,a.engine,a.output)
