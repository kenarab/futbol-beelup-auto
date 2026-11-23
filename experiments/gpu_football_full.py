"""One queued CUDA detection pass over the complete900s. No CPU fallback."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import queue
import re
import resource
import signal
import subprocess
import threading
import time

from gpu_scene3d_worker import sha,check_lock,Telemetry,board_wh

def config_guard():
    tmp=Path.home()/'home.codex/tmp'
    if any(Path(os.environ.get(k,''))!=tmp for k in ('TMPDIR','TMP','TEMP')):raise ValueError('Authorized TMP required')
    for name in ('YOLO_CONFIG_DIR','MPLCONFIGDIR'):
        p=Path(os.environ[name])
        if not p.resolve().is_relative_to(tmp.resolve()):raise ValueError('Unauthorized model config')
        p.mkdir(parents=True,exist_ok=True)
        if not os.access(p,os.W_OK):raise ValueError('Unwritable model config')
    (Path(os.environ['YOLO_CONFIG_DIR'])/'Ultralytics').mkdir(parents=True,exist_ok=True)

def stop_decoder(decoder):
    if decoder is None or decoder.poll() is not None:return
    decoder.terminate()
    try:decoder.wait(timeout=3)
    except subprocess.TimeoutExpired:
        decoder.kill();decoder.wait(timeout=3)

def run(contract_file,contract_hash,lock_file,preflight):
    config_guard()
    if sha(contract_file)!=contract_hash:raise ValueError('Contract hash changed')
    c=json.loads(contract_file.read_text());lock=json.loads(lock_file.read_text());versions=check_lock(lock)
    if (c['start'],c['end'],c['frames'],c['hz'])!=(900,1800,1800,2):raise ValueError('Full window scope changed')
    for item in (c['video'],c['weights'],c['lens']):
        if sha(item['file'])!=item['sha256']:raise ValueError('Input hash changed')
    import torch
    from ultralytics.utils import USER_CONFIG_DIR
    if Path(USER_CONFIG_DIR).resolve()!=(Path(os.environ['YOLO_CONFIG_DIR'])/'Ultralytics').resolve():raise RuntimeError('Ultralytics config fallback forbidden')
    if preflight:
        if torch.cuda.is_initialized():raise RuntimeError('Unexpected preflight CUDA initialization')
        print(json.dumps({'status':'preflight_passed','cuda_initialized':False,'versions':versions}));return
    if os.environ.get('NEXO_GPU_PROJECT')!=c['project']:raise RuntimeError('Use Nexo GPU queue')
    import cv2
    import numpy as np
    from ultralytics import YOLO
    from scene3d_probe import view_rays,rotation,remap_maps
    output=Path(c['output']);approved=Path.home()/'home.codex/experimentos'/c['project']
    if output.resolve()==approved.resolve() or not output.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong output root')
    output.mkdir(parents=True,exist_ok=False)
    metrics={'status':'started','contract_sha256':contract_hash,'versions':versions,'frames':0,'inference_seconds':0.,'views':0}
    started=time.monotonic();monitor=Telemetry(c['ram_bytes'],c['vram_mib'],output/'resources.jsonl');decoder=None;thread=None;logs=[]
    previous=signal.getsignal(signal.SIGTERM)
    def stop(signum,frame):raise InterruptedError('Interrupted/resource budget exceeded')
    signal.signal(signal.SIGTERM,stop)
    try:
        monitor.start();torch.set_num_threads(2);cv2.setNumThreads(2)
        if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable; no CPU fallback')
        device=torch.device('cuda:0');prop=torch.cuda.get_device_properties(device);monitor.require_process.set()
        torch.cuda.set_per_process_memory_fraction(c['allocator_mib']*1024**2/prop.total_memory,device)
        torch.cuda.reset_peak_memory_stats(device)
        model=YOLO(c['weights']['file']);model.to(device)
        lens=json.loads(Path(c['lens']['file']).read_text());rays,_=view_rays(1024,768,80.)
        views=[]
        for yaw in (-40,0,40):
            r=rotation(lens['view_basis_columns'],yaw,0);mx,my,ok=remap_maps(lens,r,rays)
            views.append((yaw,r,mx,my))
        cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-threads','2','-ss','900','-copyts','-i',c['video']['file'],
             '-frames:v','1800','-an','-sn','-dn','-vf',"select='gte(t,900+selected_n/2)*lt(t,1800)',showinfo",
             '-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
        decoder=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        timestamps=queue.Queue()
        def stderr_reader():
            for raw in decoder.stderr:
                line=raw.decode(errors='replace');logs.append(line)
                match=re.search(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:\s*([0-9.]+)',line)
                if match:timestamps.put((int(match[1]),float(match[2])))
            timestamps.put(None)
        thread=threading.Thread(target=stderr_reader,daemon=True);thread.start()
        with (output/'detections.jsonl').open('x',buffering=1<<20) as stream:
            header={'kind':'metadata','contract':c,'classes':model.names,'views':[{'yaw':y,'R':r.tolist(),'size':[1024,768],'fov':80.} for y,r,_,_ in views]}
            stream.write(json.dumps(header)+'\n');last_flush=time.monotonic()
            for index in range(1800):
                raw=decoder.stdout.read(1024*1024*3)
                if len(raw)!=1024*1024*3:raise RuntimeError(f'Incomplete sampled source at{index}')
                timing=timestamps.get(timeout=15)
                if timing is None:raise RuntimeError('Missing sampled source PTS')
                pts_ticks,pts=timing
                rgb=np.frombuffer(raw,np.uint8).reshape(1024,1024,3);bgr=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR);detections=[]
                for view_index,(_,_,mx,my) in enumerate(views):
                    image=cv2.remap(bgr,mx,my,cv2.INTER_LINEAR)
                    before=time.monotonic()
                    prediction=model.predict(image,device=0,imgsz=960,half=True,conf=.12,iou=.7,max_det=50,verbose=False,save=False)[0]
                    torch.cuda.synchronize();metrics['inference_seconds']+=time.monotonic()-before;metrics['views']+=1
                    for row in prediction.boxes.data.cpu().tolist():detections.append({'view':view_index,'xyxy':row[:4],'confidence':row[4],'class':int(row[5])})
                stream.write(json.dumps({'index':index,'pts':pts,'pts_ticks':pts_ticks,'detections':detections})+'\n');metrics['frames']=index+1
                if time.monotonic()-last_flush>=3:stream.flush();last_flush=time.monotonic()
                if monitor.error:raise RuntimeError(monitor.error)
        if decoder.wait(timeout=20)!=0:raise RuntimeError('Source decoder failed')
        thread.join(timeout=5);(output/'decode.log').write_text(''.join(logs))
        metrics['status']='completed';metrics['detections_sha256']=sha(output/'detections.jsonl')
        metrics['cuda_peak_allocated_bytes']=torch.cuda.max_memory_allocated();metrics['cuda_peak_reserved_bytes']=torch.cuda.max_memory_reserved()
    except BaseException as error:
        metrics['status']='failed';metrics['error']=type(error).__name__+': '+str(error);raise
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        if decoder is not None and decoder.poll() is None:
            try:
                stop_decoder(decoder)
            except BaseException as cleanup_error:metrics['decoder_cleanup_error']=type(cleanup_error).__name__+': '+str(cleanup_error)
        if thread is not None:thread.join(timeout=2)
        if logs:(output/'decode.log').write_text(''.join(logs))
        monitor.close()
        if monitor.error:metrics['status']='failed';metrics['monitor_error']=monitor.error
        metrics.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                       samples=monitor.samples,gpu_board_wh=board_wh(monitor.samples),process_io=Path('/proc/self/io').read_text())
        (output/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');signal.signal(signal.SIGTERM,previous)
        if metrics['status']!='completed' and not __import__('sys').exc_info()[0]:raise RuntimeError(metrics.get('error',metrics.get('monitor_error','Failed')))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path,required=True);p.add_argument('--sha',required=True)
    p.add_argument('--lock',type=Path,required=True);p.add_argument('--preflight',action='store_true');a=p.parse_args();run(a.contract,a.sha,a.lock,a.preflight)
