"""Codec/model interchange adapters for the full-window standing silhouette viewer."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import time
import warnings

import cv2
import numpy as np
from scene3d_page import VENDOR,vendor_script
from scene3d_probe import fisheye_project


def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def header(stream):
    h=stream.read(28)
    count,views,w,height=struct.unpack_from('<4I',h,8)
    if h[:8]!=b'UPRAW001' or count!=4500 or not 3<=views<=9 or(w,height)!=(64,128):raise ValueError('Raw observations header')
    size=struct.unpack_from('<I',h,24)[0]
    if size>65536:raise ValueError('Metadata bound')
    return json.loads(stream.read(size))


def background(raw,movie,metadata,out):
    wanted={k*50 for k in range(90)};masks=[];lens=metadata['contract']['lens'];lens=json.loads(Path(lens['file']).read_text())
    with gzip.open(raw,'rb')as f:
        header(f)
        for index in range(4500):
            h=f.read(24);_,_,_,n=struct.unpack('<IddI',h);mask=np.zeros((512,512),np.uint8)if index in wanted else None
            for _ in range(n):
                data=f.read(1256)
                if mask is None:continue
                view,kind=struct.unpack_from('<2I',data)
                if kind!=0:continue
                x0,y0,x1,y1=struct.unpack_from('<4f',data,12)
                binary=np.unpackbits(np.frombuffer(data,dtype=np.uint8,offset=232,count=1024),bitorder='little').reshape(128,64)*255
                corners=np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],float);focal=512/np.tan(np.deg2rad(40))
                rays=np.column_stack(((corners[:,0]-512)/focal,(corners[:,1]-384)/focal,np.ones(4)))
                r=np.array(metadata['views'][view]['R']);sx,sy,_=fisheye_project(rays@r.T,lens['params'])
                target=np.column_stack((sx/2,sy/2)).astype(np.float32)
                transform=cv2.getPerspectiveTransform(np.array([[0,0],[64,0],[64,128],[0,128]],np.float32),target)
                mask|=cv2.warpPerspective(binary,transform,(512,512),flags=cv2.INTER_NEAREST)
            if mask is not None:masks.append(cv2.dilate(mask,np.ones((15,15),np.uint8)))
    if len(masks)!=90:raise ValueError('Background sample-mask count')
    cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(movie),'-an','-vf',"select='gte(n,ceil(selected_n*22488/90))',scale=512:512",'-frames:v','90','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    process=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);images=[]
    try:
        for i in range(90):
            data=process.stdout.read(512*512*3)
            if len(data)!=512*512*3:raise ValueError('Background decode incomplete')
            rgb=np.frombuffer(data,np.uint8).reshape(512,512,3).astype(np.float32);rgb[masks[i]>0]=np.nan;images.append(rgb)
        if process.wait(timeout=30):raise RuntimeError(process.stderr.read().decode(errors='replace'))
    finally:
        if process.poll()is None:process.kill();process.wait(timeout=5)
    stack=np.stack(images);del images
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        clean=np.nanpercentile(stack,65,axis=0,overwrite_input=True)
    bad=~np.isfinite(clean).all(axis=2);clean=np.nan_to_num(clean,nan=70).clip(0,255).astype(np.uint8)
    if bad.any():clean=cv2.inpaint(clean,bad.astype(np.uint8)*255,3,cv2.INPAINT_TELEA)
    cv2.imwrite(str(out/'background.jpg'),cv2.cvtColor(clean,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,94])
    cv2.imwrite(str(out.parent/'background-untextured-check.jpg'),cv2.cvtColor(clean,cv2.COLOR_RGB2BGR))
    return {'observed_samples':90,'method':'person-masked65th percentile across900s, dilated body exclusions; unavailable pixels inpainted','inpainted_pixels':int(bad.sum()),'shadow_removal':'temporal background estimate, not a calibrated light model'}


def run(observations,scene_file,engine,vendor,out,keys,background_from=None):
    started=time.monotonic();cv2.setNumThreads(2)
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if out.exists()or out.resolve()==approved.resolve()or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('New authorized experiment output')
    if shutil.disk_usage(approved).free<11*2**30:raise ValueError('Disk reserve')
    raw=observations/'observations.bin.gz';metrics=json.loads((observations/'metrics.json').read_text())
    if metrics['status']!='completed'or metrics['samples']!=4500 or sha(raw)!=metrics['observations_sha256']:raise ValueError('Need completed full-window observations')
    with gzip.open(raw,'rb')as stream:meta=header(stream)
    scene=json.loads(scene_file.read_text());out.mkdir(parents=True);package=out/'package';package.mkdir()
    config=out/'config.bin'
    with config.open('xb')as f:
        f.write(b'USTAND02');lens=scene['lens'];f.write(struct.pack('<6d',*(lens['params'][k]for k in ('cx','cy','f','k1','k2')),lens['circle_radius']))
        f.write(struct.pack('<3d',*scene['camera_world']));f.write(np.asarray(scene['world_to_source_camera'],dtype='<f8').T.tobytes())
        f.write(struct.pack('<I',len(meta['views'])))
        for view in meta['views']:f.write(np.asarray(view['R'],dtype='<f8').T.tobytes())
        f.write(struct.pack('<2d',scene['goals']['L'],scene['goals']['W']))
    process=subprocess.Popen([str(engine),'--standing',str(config),str(out/'engine')],stdin=subprocess.PIPE)
    try:
        with gzip.open(raw,'rb')as f:shutil.copyfileobj(f,process.stdin,length=4<<20)
        process.stdin.close()
        if process.wait(timeout=1200):raise RuntimeError('Standing geometry failed')
    finally:
        if process.poll()is None:process.kill();process.wait(timeout=5)
    result=json.loads((out/'engine/metrics.json').read_text());chunks=[]
    for p in sorted((out/'engine').glob('*.bin')):
        if p.stat().st_size>8<<20:raise ValueError('Mesh chunk exceeds portal limit')
        shutil.copyfile(p,package/p.name)
        if p.name.startswith('people-'):chunks.append({'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p)})
    if background_from is not None:
        image=cv2.imread(str(background_from))
        if image is None or image.shape!=(512,512,3):raise ValueError('Reviewed background photo missing')
        shutil.copyfile(background_from,package/'background.jpg')
        bg={'observed_samples':90,'method':'reused visually inspected unstyled photo from full-window masked65th percentile','source_photo_sha256':sha(background_from),'inpainted_pixels':None,'limitations':'initial background count not recorded before packaging interruption'}
    else:bg=background(raw,Path(meta['contract']['video']['file']),meta,package)
    (out/'background-metrics.json').write_text(json.dumps(bg,indent=2)+'\n')
    finish(observations,scene,engine,vendor,out,meta,bg,started,keys)


def finish(observations,scene,engine,vendor,out,meta,bg,started,keys):
    package=out/'package';raw=observations/'observations.bin.gz';result=json.loads((out/'engine/metrics.json').read_text())
    if result['status']!='completed' or result['samples']!=4500 or not(package/'background.jpg').exists():raise ValueError('Cannot resume incomplete stages')
    chunks=[{'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(package.glob('people-*.bin'))]
    if len(chunks)!=30:raise ValueError('Need all900s geometry chunks')
    if not(package/'appearance.mp4').exists():shutil.copyfile(meta['contract']['video']['file'],package/'appearance.mp4')
    if sha(package/'appearance.mp4')!=meta['contract']['video']['sha256']:raise ValueError('Appearance changed')
    (package/'appearance.mp4').chmod(0o400)
    if not(package/'appearance-keyframes.mp4').exists():shutil.copyfile(keys,package/'appearance-keyframes.mp4')
    if sha(package/'appearance-keyframes.mp4')!=sha(keys):raise ValueError('Keyframe texture changed')
    (package/'appearance-keyframes.mp4').chmod(0o400)
    for name in VENDOR:vendor_script(vendor,name);shutil.copyfile(vendor/name,package/name)
    config={'chunks':chunks,'camera':scene['camera_world'],'goals':scene['goals'],'samples':4500,'duration':900,'fps_geometry':5,'initial_time':210,
            'people_range':[result['people_min'],result['people_max']],'source_window':[900,1800],'frames_per_chunk':150}
    (package/'viewer.js').write_text('const CONFIG='+json.dumps(config)+';\n'+Path(__file__).with_name('standing_viewer.js').read_text())
    shutil.copyfile(Path(__file__).with_name('standing_viewer.html'),package/'index.html')
    mime={'.html':'text/html','.js':'text/javascript','.mp4':'video/mp4','.bin':'application/octet-stream','.jpg':'image/jpeg'}
    files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'mime':mime[p.suffix]}for p in sorted(package.iterdir())]
    total=sum(f['bytes']for f in files)
    if total>1000000000:raise ValueError('Owner1GB final limit')
    report={'date':'2026-11-23','status':'completed','elapsed_seconds':time.monotonic()-started,'files':files,'bytes':total,'geometry':result,'background':bg,'gpu_metrics_sha256':sha(observations/'metrics.json'),'observations_sha256':sha(raw),'engine_sha256':sha(engine),'process_io':Path('/proc/self/io').read_text()}
    (out/'export-metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    manifest={'schema':'futbol-standing-900s/1','entrypoint':'index.html','files':files,
              'interactive':{'scripts':['three.min.js','OrbitControls.js','viewer.js'],'binaries':['background.bin']+[c['file']for c in chunks]},
              'large_files':{p.name:p.stat().st_size for p in package.glob('*.mp4')if p.stat().st_size>8<<20},
              'source':{'window':[900,1800],'samples':4500,'native_appearance_frames':22488,'observations_sha256':sha(raw),'timeline_sha256':meta['contract']['timeline']['sha256']},
              'binary_format':{'mesh_magic':'UPMESH01','endianness':'little','header':'magic8,frame_count:u32,start_sample:u32,maskW:u32,maskH:u32,controlColumns:u32,controlRows:u32 (32bytes)','frame':'source_index:u32,sourcePTS:f64,presentation:f64,people_count:u32 (24bytes)','body':'id:u32,confidence:f32,height:f32,foot:3f32,flags:u32,source_bbox:4f32,45control_nodes(eachXYZ:3f32+UV:2u16),mask:1024bytes little-bitorder64x128,normal:3f32,thickness:f32 (1804bytes)','background':'UPBG0001,vertex_count:u32,index_count:u32,verticesXYZUV:5f32,indices:u16','units':'inherited approximate court calibration, standing body prior; not verified metric anatomy'},
              'client_limits':{'resident_chunks':2,'maximum_people':28,'model':'one connected extruded image-derived mask per observed person; holes retained','gpu_ram_target_bytes':128<<20},
              'limitations':['Complete900s temporal window;4500geometry observations at5Hz,22488original appearance frames.','Connected standing silhouettes with assumed6cm thickness, not recovered hidden body volume.','Ground calibration/feet/pose/tracks and team assignments remain provisional; count10/5+5 cannot invent missing observations.','Static background removes moving body/shadow imagery temporally; residual artifacts remain subject to visual inspection.','No calibrated light origins, ball-height reconstruction or learned play-prediction claims.'],'background_estimate':bg,'export_metrics_sha256':sha(out/'export-metrics.json')}
    (package/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'package':str(package),'bytes':total,'geometry_people_range':config['people_range'],'elapsed_seconds':time.monotonic()-started}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--observations',type=Path,required=True);p.add_argument('--scene',type=Path,required=True);p.add_argument('--engine',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--resume-package',action='store_true');p.add_argument('--keyframes',type=Path,required=True);p.add_argument('--background-from',type=Path)
    a=p.parse_args()
    if a.resume_package:
        with gzip.open(a.observations/'observations.bin.gz','rb')as stream:meta=header(stream)
        path=a.output/'background-metrics.json'
        bg=json.loads(path.read_text())if path.exists()else{'observed_samples':90,'method':'person-masked65th percentile/dilation; completed background reused after packaging interruption','inpainted_pixels':None,'unrecorded_value':'initial packaging stopped after background completed and before its metrics were saved'}
        finish(a.observations,json.loads(a.scene.read_text()),a.engine,a.vendor,a.output,meta,bg,time.monotonic(),a.keyframes)
    else:run(a.observations,a.scene,a.engine,a.vendor,a.output,a.keyframes,a.background_from)
