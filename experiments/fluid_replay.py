"""Bounded real-frame replay: codec/OpenCV adapter to the shared Rust camera engine."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import time

import cv2
import numpy as np

from optical_sweep import digest
from scene3d_probe import remap_maps, view_rays


def validate_pts(pts):
    if len(pts)!=100:raise ValueError('Expected100native frames')
    steps=np.diff(pts)
    drift=np.array(pts)-pts[0]-np.arange(100)/25
    if min(steps)<=0 or max(steps)>=.08 or max(abs(drift))>.025 or abs(pts[0]-938)>.04:
        raise ValueError('Native sequence has a gap, reorder or excessive cadence drift')
    return {'minimum_step':float(min(steps)),'maximum_step':float(max(steps)),
            'max_absolute_cfr_drift':float(max(abs(drift)))}


def decode(video, scratch):
    command=['ffmpeg','-hide_banner','-loglevel','info','-threads','2','-ss','938','-copyts','-i',str(video),
             '-frames:v','100','-an','-sn','-dn','-vf','showinfo','-pix_fmt','rgb24','-fps_mode','passthrough',
             '-f','rawvideo','pipe:1']
    run=subprocess.run(command,capture_output=True,check=True,timeout=180)
    if len(run.stdout)!=100*1024*1024*3:raise ValueError('Incomplete native source frames')
    log=run.stderr.decode(errors='replace')
    (scratch/'decode.log').write_text(log)
    timebase=re.search(r'config in time_base:\s*(\d+)/(\d+)',log)
    if timebase is None:raise ValueError('Decoder time base absent')
    scale=int(timebase[1])/int(timebase[2])
    pts=[int(v)*scale for v in re.findall(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:',log)][:100]
    # Keep every native frame; record rather than erase the container's cadence jitter.
    validate_pts(pts)
    source=np.frombuffer(run.stdout,dtype=np.uint8).reshape(100,1024,1024,3)
    rgb=np.stack([cv2.resize(f,(512,512),interpolation=cv2.INTER_AREA) for f in source])
    gray=np.stack([cv2.resize(cv2.cvtColor(f,cv2.COLOR_RGB2GRAY),(256,256),interpolation=cv2.INTER_AREA) for f in source])
    hashes=[hashlib.sha256(f.tobytes()).hexdigest() for f in source]
    return source,rgb,gray,pts,hashes,command


def match_keys(source,pts,lens,folder):
    # Compare to the SAME saved rectilinear RGB used for the legacy MoGe inference.
    rays,_=view_rays(518,388,80)
    result=[]
    with np.load(folder/'rot-vitl9-938.npz',allow_pickle=False) as data:
        mx,my,_=remap_maps(lens,data['centro_R'],rays)
    for key in range(8):
        requested=938+key/2
        with np.load(folder/f'rot-vitl9-{requested:g}.npz',allow_pickle=False) as data:
            target=data['centro_img'].astype(np.int16)
        candidates=np.argsort(np.abs(np.array(pts)-requested))[:3]
        errors=[]
        for index in candidates:
            image=cv2.remap(source[index],mx,my,cv2.INTER_LINEAR)
            errors.append((float(np.abs(image.astype(np.int16)-target).mean()),int(index)))
        error,index=min(errors)
        if error>0.1:raise ValueError(f'Cannot establish legacy keyframe PTS: {requested}, RGB MAE {error}')
        result.append({'requested':requested,'source_index':index,'matched_pts':pts[index],'rgb_mean_abs_error':error})
    if len({r['source_index'] for r in result})!=8:raise ValueError('Keyframe matches not unique')
    return result


def bracket(pts,keys):
    times=[k['matched_pts'] for k in keys]
    a=max((i for i,t in enumerate(times) if t<=pts+1e-6),default=0)
    b=min(a+1,7) if pts>=times[a] else a
    weight=(pts-times[a])/(times[b]-times[a]) if b!=a else 0.
    return a,b,max(0.,min(1.,weight))


def pack(path,cloud,lens,rgb,gray,pts,keys,palette='coarse',reuse_flow=None):
    start=time.monotonic()
    flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    xx,yy=np.meshgrid(np.arange(256,dtype=np.float32),np.arange(256,dtype=np.float32))
    stats=[]
    with ExitStack() as stack:
        stream=stack.enter_context(path.open('xb',buffering=8<<20))
        old=stack.enter_context(reuse_flow.open('rb',buffering=8<<20)) if reuse_flow else None
        data=cloud.read_bytes()
        header=(b'FSRPLY01'+struct.pack('<5Id',100,512,256,720,540,25.)+
                struct.pack('<6d',*(lens['params'][k] for k in ('cx','cy','f','k1','k2')),lens['circle_radius'])+
                struct.pack('<I',len(data))+data)
        if old and old.read(len(header))!=header:raise ValueError('Reused flow header/cloud mismatch')
        stream.write(header)
        last_flush=time.monotonic()
        for index,t in enumerate(pts):
            a,b,alpha=bracket(t,keys)
            metadata=struct.pack('<dIId',t,a,b,alpha)
            if old and old.read(len(metadata))!=metadata:raise ValueError('Reused flow timing mismatch')
            stream.write(metadata)
            posterized=(rgb[index]//32)*32+16 if palette=='coarse' else rgb[index]
            stream.write(posterized.tobytes())
            if old:old.seek(512*512*3,1)
            reliability=[]
            for key in (a,b):
                if old:
                    data=old.read(256*256*3*4)
                    if len(data)!=256*256*3*4:raise ValueError('Truncated reused flow')
                    stream.write(data)
                    reliability.append(float(np.frombuffer(data,dtype='<f4').reshape(-1,3)[:,2].mean()))
                    continue
                target=gray[keys[key]['source_index']]
                if keys[key]['source_index']==index:
                    f=np.zeros((256,256,2),np.float32)
                else:f=flow.calc(gray[index],target,None)
                warped=cv2.remap(target,xx+f[...,0],yy+f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
                error=np.abs(warped.astype(np.int16)-gray[index].astype(np.int16))
                confidence=(error<30)&(np.linalg.norm(f,axis=-1)<48)
                fields=np.dstack((f,confidence.astype(np.float32))).astype('<f4')
                stream.write(fields.tobytes())
                reliability.append(float(confidence.mean()))
            stats.append({'pts':t,'keys':[a,b],'alpha':alpha,'flow_heuristic_valid_fraction':reliability})
            if time.monotonic()-last_flush>=3:stream.flush();last_flush=time.monotonic()
        if old and old.read(1):raise ValueError('Trailing reused flow input')
    return {'elapsed_seconds':time.monotonic()-start,'flow':'OpenCV DIS PRESET_MEDIUM; current-to-keyframe',
            'confidence':'photometric absolute grayscale error<30 and displacement<48 at256square; heuristic, not accuracy',
            'measurements':stats}


def encode(raw,target):
    if raw.stat().st_size!=100*720*540*3:raise ValueError('Incomplete replay output')
    command=['ffmpeg','-nostdin','-hide_banner','-v','error','-n','-f','rawvideo','-pixel_format','rgb24',
             '-video_size','720x540','-framerate','25','-i',str(raw),'-an',
             '-vf','scale=360:270:flags=area,scale=720:540:flags=neighbor',
             '-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
    subprocess.run(command,check=True,capture_output=True,timeout=120)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
        '-show_entries','stream=width,height,nb_read_frames,duration,r_frame_rate','-of','json',str(target)]))['streams'][0]
    if (int(probe['nb_read_frames'])!=100 or probe['r_frame_rate']!='25/1' or abs(float(probe['duration'])-4)>0.001):
        raise ValueError(f'Bad replay count/timing: {probe}')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(target),'-f','null','-'],check=True,capture_output=True,timeout=60)
    return {'file':target.name,'sha256':digest(target),'bytes':target.stat().st_size,'probe':probe,'full_decode':'passed','command':command}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('video','source','cloud','lens','scratch','engine','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    parser.add_argument('--palette',choices=('coarse','natural'),default='coarse')
    parser.add_argument('--camera',choices=('small','raised'),default='small')
    parser.add_argument('--reuse-flow',type=Path)
    args=parser.parse_args()
    import os
    required=Path.home()/'home.codex/tmp'
    if any(Path(os.environ.get(k,''))!=required for k in ('TMPDIR','TMP','TEMP')):raise ValueError('Set authorized TMP variables')
    if not args.scratch.resolve().is_relative_to(required.resolve()):raise ValueError('Unauthorized scratch location')
    args.scratch.mkdir(parents=True,exist_ok=False);args.output.mkdir(parents=True,exist_ok=False)
    cv2.setNumThreads(4);start=time.monotonic()
    lens=json.loads(args.lens.read_text());source,rgb,gray,pts,hashes,decoder=decode(args.video,args.scratch)
    keys=match_keys(source,pts,lens,args.source);del source
    packing=pack(args.scratch/'input.bin',args.cloud,lens,rgb,gray,pts,keys,args.palette,args.reuse_flow)
    engine_command=[str(args.engine),'--replay',str(args.scratch/'input.bin'),str(args.scratch/'render')]
    if args.camera=='raised':engine_command.append('--raised')
    subprocess.run(engine_command,check=True,timeout=180)
    videos=[encode(args.scratch/f'render/{name}.rgb',args.output/f'{name}.mp4') for name in ('fixed','flow','source')]
    metrics=json.loads((args.scratch/'render/metrics.json').read_text())
    manifest={'schema':'fluid-gameplay/1','input_head':'dbccf06','source_video':str(args.video),
        'native_pts':pts,'native_cadence':validate_pts(pts),'native_rgb_sha256':hashes,'unique_source_frames':len(set(hashes)),'key_matches':keys,
        'cloud_sha256':digest(args.cloud),'lens_sha256':digest(args.lens),'input_block_sha256':digest(args.scratch/'input.bin'),
        'engine_sha256':digest(args.engine),'packing':packing,'videos':videos,'metrics':metrics,
        'engine_io':(args.scratch/'render/engine-io.txt').read_text(),'opencv':cv2.__version__,
        'palette':args.palette,'camera':args.camera,'reused_flow_sha256':digest(args.reuse_flow) if args.reuse_flow else None,
        'engine_command':engine_command,'adapter_sha256':digest(Path(__file__)),
        'elapsed_seconds':time.monotonic()-start,'decoder_command':decoder,
        'limitations':'Native25fps current color; sparse2fps inferred depth interpolated/flow-warped, not new25fps depth; no validated identity/anonymization, ball tracking or metric geometry'}
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'elapsed_seconds':manifest['elapsed_seconds'],'keys':keys,
                      'unique_source_frames':len(set(hashes)),'render_seconds':metrics['elapsed_seconds']},indent=2))


if __name__=='__main__':main()
