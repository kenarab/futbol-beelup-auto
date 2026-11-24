"""Queued full-window segmentation/pose observations; no body geometry is invented here."""
import argparse
import gzip
import json
import math
import os
from pathlib import Path
import resource
import signal
import struct
import subprocess
import time

from gpu_football_full import config_guard, stop_decoder
from gpu_scene3d_worker import Telemetry, board_wh, check_lock, sha


def run(contract_file,contract_hash,lock_file,preflight=False):
    config_guard()
    if sha(contract_file)!=contract_hash:raise ValueError('Contract changed')
    c=json.loads(contract_file.read_text());versions=check_lock(json.loads(lock_file.read_text()))
    if (c['start'],c['end'],c['samples'],c['hz'],c['source_frames'],c['max_runs'])!=(900,1800,4500,5,22488,1):raise ValueError('Window contract changed')
    if not 3<=len(c['views'])<=9 or any(len(v)!=2 or not all(isinstance(x,(float,int))for x in v)for v in c['views']):raise ValueError('Bounded view contract')
    if len(c['view_rotations'])!=len(c['views']):raise ValueError('Missing reviewed view matrices')
    if c['imgsz']!=1280:raise ValueError('Reviewed quality resolution changed')
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto';out=Path(c['output'])
    if out.exists() or out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('New experiment output required')
    if not 0<c['allocator_mib']<c['vram_mib']<=6144 or c['ram_bytes']>4*1024**3:raise ValueError('Resource scope')
    for key in ('video','timeline','lens','segmentation','pose'):
        p=Path(c[key]['file'])
        if not p.resolve().is_relative_to((Path.home()/'home.codex').resolve()) or sha(p)!=c[key]['sha256']:raise ValueError('Input changed: '+key)
    import torch
    from ultralytics import YOLO
    from ultralytics.utils import USER_CONFIG_DIR
    if Path(USER_CONFIG_DIR).resolve()!=(Path(os.environ['YOLO_CONFIG_DIR'])/'Ultralytics').resolve():raise RuntimeError('Forbidden config fallback')
    if preflight:
        for key,task in (('segmentation','segment'),('pose','pose')):
            model=YOLO(c[key]['file'])
            if model.task!=task:raise ValueError('Wrong checkpoint task')
        if torch.cuda.is_initialized():raise RuntimeError('Preflight must not initialize CUDA')
        print(json.dumps({'status':'preflight_passed','cuda_initialized':False,'versions':versions,'rss_peak_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}));return
    if os.environ.get('NEXO_GPU_PROJECT')!=c['project']:raise RuntimeError('Use Nexo queue')
    import cv2
    import numpy as np
    from scene3d_probe import view_rays,rotation,remap_maps
    out.mkdir(parents=True,exist_ok=False);started=time.monotonic();decoder=None
    monitor=Telemetry(c['ram_bytes'],c['vram_mib'],out/'resources.jsonl')
    metrics={'status':'started','samples':0,'views':0,'segmentation_instances':0,'pose_instances':0,'inference_seconds':0.,'contract_sha256':contract_hash}
    previous=signal.getsignal(signal.SIGTERM)
    def stop(signum,frame):raise InterruptedError('Worker interrupted or exceeded resources')
    signal.signal(signal.SIGTERM,stop)
    try:
        monitor.start();torch.set_num_threads(2);cv2.setNumThreads(2)
        if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable; no fallback')
        torch.cuda.set_per_process_memory_fraction(c['allocator_mib']*1024**2/torch.cuda.get_device_properties(0).total_memory,0)
        monitor.require_process.set();torch.cuda.reset_peak_memory_stats()
        models=[YOLO(c[key]['file']).to('cuda:0')for key in ('segmentation','pose')]
        with gzip.open(c['timeline']['file'],'rt') as f:timeline=[json.loads(line)for line in f]
        if len(timeline)!=22488 or any(r['index']!=i for i,r in enumerate(timeline)):raise ValueError('Source timeline length/order')
        lens=json.loads(Path(c['lens']['file']).read_text());rays,_=view_rays(1024,768,80.)
        views=[]
        for (yaw,pitch),matrix in zip(c['views'],c['view_rotations']):
            r=np.asarray(matrix,dtype=float)
            if r.shape!=(3,3)or not np.allclose(r.T@r,np.eye(3),atol=1e-6)or np.linalg.det(r)<.999:raise ValueError('Invalid reviewed rotation')
            mx,my,_=remap_maps(lens,r,rays);views.append((yaw,r,mx,my))
        cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',c['video']['file'],'-an','-sn','-dn',
             '-vf',"select='gte(n,ceil(selected_n*22488/4500))'",'-frames:v','4500','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
        logroot=Path(os.environ['TMPDIR'])/'football-standing-20261123';logroot.mkdir(exist_ok=True)
        with (logroot/'decode.log').open('wb',buffering=65536) as log:
            decoder=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log)
            metadata={'contract':c,'views':[{'yaw':y,'R':r.tolist(),'size':[1024,768],'fov':80.}for y,r,_,_ in views],
                      'format':'UPRAW001; frames source_index:u32,sourcePTS:f64,presentation:f64,count:u32; records view:u32,kind:u32,confidence+box:5f32,keypoints:51f32,mask:1024bytes little-bitorder64x128'}
            head=json.dumps(metadata).encode()
            with (out/'observations.bin.gz').open('xb',buffering=4<<20) as rawtarget:
                with gzip.GzipFile(filename='',fileobj=rawtarget,mode='wb',compresslevel=3,mtime=0) as target:
                    target.write(b'UPRAW001'+struct.pack('<5I',4500,len(views),64,128,len(head))+head);last_flush=time.monotonic()
                    empty=np.zeros((128,64),np.uint8).tobytes();del empty
                    for index in range(4500):
                        if time.monotonic()-started>c['wall_seconds']-15:raise TimeoutError('Bounded wall budget')
                        data=decoder.stdout.read(1024*1024*3)
                        if len(data)!=1024*1024*3:raise RuntimeError('Incomplete source sample '+str(index))
                        source_index=math.ceil(index*22488/4500);timing=timeline[source_index]
                        image=np.frombuffer(data,np.uint8).reshape(1024,1024,3);records=[]
                        for view,(_,_,mx,my) in enumerate(views):
                            corrected=cv2.remap(image,mx,my,cv2.INTER_LINEAR)
                            for kind,model in enumerate(models):
                                begin=time.monotonic()
                                prediction=model.predict(corrected,device=0,imgsz=c['imgsz'],half=True,classes=[0],conf=.12,iou=.7,max_det=30,
                                                         retina_masks=True,verbose=False,save=False)[0]
                                torch.cuda.synchronize();metrics['inference_seconds']+=time.monotonic()-begin
                                boxes=prediction.boxes.data.cpu().numpy()
                                poses=prediction.keypoints.data.cpu().numpy() if kind==1 and prediction.keypoints is not None else None
                                masks=prediction.masks.data.cpu().numpy() if kind==0 and prediction.masks is not None else None
                                for j,box in enumerate(boxes):
                                    mask=np.zeros((128,64),np.uint8);kp=np.zeros((17,3),np.float32)
                                    if masks is not None:
                                        x0,y0,x1,y1=np.clip(np.rint(box[:4]),[0,0,1,1],[1023,767,1024,768]).astype(int)
                                        crop=masks[j,y0:y1,x0:x1]
                                        if crop.size:mask=(cv2.resize(crop,(64,128),interpolation=cv2.INTER_NEAREST)>.5).astype(np.uint8)
                                    if poses is not None:kp=poses[j]
                                    records.append(struct.pack('<2I5f',view,kind,float(box[4]),*map(float,box[:4]))+np.asarray(kp,dtype='<f4').tobytes()+np.packbits(mask,bitorder='little').tobytes())
                                metrics['segmentation_instances' if kind==0 else 'pose_instances']+=len(boxes)
                                metrics['views']+=1
                        target.write(struct.pack('<IddI',source_index,timing['source_pts'],timing['presentation_seconds'],len(records)))
                        for record in records:target.write(record)
                        metrics['samples']=index+1
                        if time.monotonic()-last_flush>=3:
                            target.flush();rawtarget.flush();last_flush=time.monotonic()
                            (out/'progress.json').write_text(json.dumps({'samples':index+1,'of':4500,'source_pts':timing['source_pts'],'elapsed_seconds':time.monotonic()-started})+'\n')
                            if rawtarget.tell()>c['output_bytes']:raise RuntimeError('Output budget')
                        if monitor.error:raise RuntimeError(monitor.error)
            if decoder.wait(timeout=20)!=0:raise RuntimeError('Decoder failed')
        metrics.update(status='completed',observations_sha256=sha(out/'observations.bin.gz'),cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved())
    except BaseException as e:metrics.update(status='failed',error=type(e).__name__+': '+str(e));raise
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        try:stop_decoder(decoder)
        except BaseException as e:metrics['cleanup_error']=type(e).__name__+': '+str(e)
        monitor.close()
        if monitor.error:metrics.update(status='failed',monitor_error=monitor.error)
        metrics.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                       samples_telemetry=monitor.samples,gpu_board_wh=board_wh(monitor.samples),process_io=Path('/proc/self/io').read_text())
        (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');signal.signal(signal.SIGTERM,previous)
        if metrics['status']!='completed' and not __import__('sys').exc_info()[0]:raise RuntimeError('Worker measurement failed')
    print(json.dumps({k:v for k,v in metrics.items()if k!='samples_telemetry'}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--sha',required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--preflight',action='store_true')
    a=p.parse_args();run(a.contract,a.sha,a.lock,a.preflight)
