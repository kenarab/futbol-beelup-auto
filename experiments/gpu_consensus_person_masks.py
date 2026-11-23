"""One queued person-mask pass; preserves the accepted consensus renderer unchanged."""
import argparse
import json
import os
from pathlib import Path
import resource
import signal
import struct
import time

from gpu_football_full import config_guard
from gpu_scene3d_worker import Telemetry, board_wh, check_lock, sha


def cached_header(stream):
    header=stream.read(88)
    if len(header)!=88 or header[:8]!=b'FSRPLY01':raise ValueError('Wrong accepted replay block')
    if struct.unpack_from('<5Id',header,8)!=(100,512,256,720,540,25.):raise ValueError('Replay scope changed')
    cloud=struct.unpack_from('<I',header,84)[0]
    if cloud>16<<20:raise ValueError('Cloud bound')
    stream.seek(cloud,1)


def run(contract_file,contract_hash,lock_file,preflight=False):
    config_guard()
    if sha(contract_file)!=contract_hash:raise ValueError('Contract changed')
    c=json.loads(contract_file.read_text());lock=json.loads(lock_file.read_text());versions=check_lock(lock)
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto';out=Path(c['output'])
    if out.exists() or out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong/new output required')
    if (c['frames'],c['width'],c['height'],c['max_runs'])!=(100,512,512,1):raise ValueError('Mask scope changed')
    if c['ram_bytes']>4*1024**3 or not 0<c['allocator_mib']<c['vram_mib']<=6144:raise ValueError('Invalid resources')
    for key in ('input','weights'):
        p=Path(c[key]['file'])
        if not p.resolve().is_relative_to((Path.home()/'home.codex').resolve()) or sha(p)!=c[key]['sha256']:raise ValueError('Input changed')
    with Path(c['input']['file']).open('rb') as stream:cached_header(stream)
    import torch
    from ultralytics import YOLO
    from ultralytics.utils import USER_CONFIG_DIR
    if Path(USER_CONFIG_DIR).resolve()!=(Path(os.environ['YOLO_CONFIG_DIR'])/'Ultralytics').resolve():raise RuntimeError('Forbidden config fallback')
    if preflight:
        model=YOLO(c['weights']['file'])
        if model.task!='segment' or model.names[0]!='person' or torch.cuda.is_initialized():raise RuntimeError('Wrong model/CUDA preflight')
        print(json.dumps({'status':'preflight_passed','cuda_initialized':False,'task':model.task,
                          'rss_peak_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'versions':versions}));return
    if os.environ.get('NEXO_GPU_PROJECT')!=c['project']:raise RuntimeError('Use Nexo GPU queue')
    import cv2
    import numpy as np
    out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
    monitor=Telemetry(c['ram_bytes'],c['vram_mib'],out/'resources.jsonl')
    metrics={'status':'started','frames':0,'contract_sha256':contract_hash,'mask_counts':[],'inference_seconds':0.}
    previous=signal.getsignal(signal.SIGTERM)
    def stop(signum,frame):raise InterruptedError('Mask pass interrupted/budget exceeded')
    signal.signal(signal.SIGTERM,stop)
    try:
        monitor.start();torch.set_num_threads(2);cv2.setNumThreads(2)
        if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable; no fallback')
        torch.cuda.set_per_process_memory_fraction(c['allocator_mib']*1024**2/torch.cuda.get_device_properties(0).total_memory,0)
        monitor.require_process.set();torch.cuda.reset_peak_memory_stats()
        model=YOLO(c['weights']['file'])
        if model.task!='segment' or model.names[0]!='person':raise RuntimeError('Wrong segmentation checkpoint')
        model.to('cuda:0')
        with Path(c['input']['file']).open('rb') as stream,(out/'person-masks.bin').open('xb',buffering=4<<20) as target:
            cached_header(stream);target.write(b'PMSK0001'+struct.pack('<3I',100,512,512));last_pts=937.;last_flush=time.monotonic()
            for index in range(100):
                metadata=stream.read(24)
                if len(metadata)!=24:raise ValueError('Truncated temporal metadata')
                pts=struct.unpack_from('<d',metadata)[0]
                if not last_pts<pts<942.1:raise ValueError('Source time changed')
                last_pts=pts;rgb=stream.read(512*512*3)
                if len(rgb)!=512*512*3:raise ValueError('Truncated cached RGB')
                stream.seek(2*256*256*3*4,1)
                image=np.frombuffer(rgb,np.uint8).reshape(512,512,3)
                begin=time.monotonic()
                prediction=model.predict(cv2.cvtColor(image,cv2.COLOR_RGB2BGR),device=0,imgsz=960,
                                         half=True,classes=[0],conf=.10,iou=.7,max_det=40,
                                         retina_masks=True,verbose=False,save=False)[0]
                torch.cuda.synchronize();metrics['inference_seconds']+=time.monotonic()-begin
                if prediction.masks is None:mask=np.zeros((512,512),np.uint8)
                else:
                    if tuple(prediction.masks.data.shape[1:])!=(512,512):raise ValueError('Unexpected native mask shape')
                    mask=(torch.any(prediction.masks.data>.5,dim=0).to(torch.uint8).cpu().numpy()*255)
                mask=cv2.dilate(mask,np.ones((3,3),np.uint8))
                target.write(struct.pack('<d',pts));target.write(mask.tobytes())
                metrics['mask_counts'].append({'pts':pts,'person_instances':len(prediction.boxes),'pixels':int((mask>0).sum())});metrics['frames']=index+1
                if time.monotonic()-last_flush>3:target.flush();last_flush=time.monotonic()
            if stream.read(1):raise ValueError('Trailing replay data')
        if monitor.error:raise RuntimeError(monitor.error)
        metrics['cuda_peak_allocated_bytes']=torch.cuda.max_memory_allocated();metrics['cuda_peak_reserved_bytes']=torch.cuda.max_memory_reserved();metrics['status']='completed'
    except BaseException as error:
        metrics.update(status='failed',error=type(error).__name__+': '+str(error));raise
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN);monitor.close()
        if monitor.error:metrics.update(status='failed',monitor_error=monitor.error)
        metrics.update(wall_seconds=time.monotonic()-start,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                       samples=monitor.samples,gpu_board_wh=board_wh(monitor.samples),process_io=Path('/proc/self/io').read_text())
        if (out/'person-masks.bin').exists():metrics['mask_sha256']=sha(out/'person-masks.bin')
        (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');signal.signal(signal.SIGTERM,previous)
        if metrics['status']!='completed' and not __import__('sys').exc_info()[0]:raise RuntimeError('Mask pass failed')
    print(json.dumps({k:v for k,v in metrics.items() if k not in ('samples','mask_counts','process_io')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contract',type=Path,required=True);p.add_argument('--sha',required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--preflight',action='store_true')
    a=p.parse_args();run(a.contract,a.sha,a.lock,a.preflight)
