"""One admitted two-frame MoGe2 GPU pilot. --preflight never initializes CUDA."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

PROCESS_STARTED=time.monotonic()
sys.path.insert(0,str(Path(__file__).resolve().parent))


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda:stream.read(8<<20),b''):digest.update(data)
    return digest.hexdigest()


def tree_sha(path):
    digest=hashlib.sha256();path=Path(path)
    for file in sorted(path.rglob('*.py')):
        digest.update(str(file.relative_to(path)).encode()+b'\0'+file.read_bytes()+b'\0')
    return digest.hexdigest()


def check_lock(lock):
    versions={}
    for name,expected in lock['modules'].items():
        module=importlib.import_module(name);file=Path(module.__file__)
        actual={'version':getattr(module,'__version__','unversioned'),'sha256':sha(file)}
        if actual!=expected:raise ValueError(f'Runtime lock mismatch: {name}')
        versions[name]=actual
    for name,expected in lock['source_packages'].items():
        module=importlib.import_module(name)
        if tree_sha(Path(module.__file__).parent)!=expected:raise ValueError(f'Source package mismatch: {name}')
    for name,expected in lock['project_files'].items():
        if sha(Path(__file__).resolve().parent/name)!=expected:raise ValueError(f'Project dependency mismatch: {name}')
    return versions


def rss_bytes():
    try:return int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
    except OSError:return None


class Telemetry:
    def __init__(self,ram_bytes,process_vram_mib,path):
        self.samples=[];self.running=threading.Event();self.running.set();self.error=None
        self.ram_bytes=ram_bytes;self.process_vram_mib=process_vram_mib
        self.path=path
        self.ready=threading.Event();self.require_process=threading.Event()
        self.thread=threading.Thread(target=self.sample,daemon=True)
    def sample(self):
        try:
            with self.path.open('x',buffering=1<<20) as stream:self.sample_rows(stream)
        except BaseException as error:
            self.error=f'Telemetry failed: {type(error).__name__}: {error}'
            self.samples.append({'monotonic':time.monotonic(),'monitor_error':self.error})
            self.ready.set()
            if self.running.is_set():os.kill(os.getpid(),signal.SIGTERM)
    def sample_rows(self,stream):
        last_flush=time.monotonic()
        while self.running.is_set():
            row={'monotonic':time.monotonic(),'rss_bytes':rss_bytes()}
            if row['rss_bytes'] is None:raise RuntimeError('RSS measurement unavailable')
            p=subprocess.run(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,power.draw,temperature.gpu',
                                  '--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=3)
            lines=p.stdout.strip().splitlines()
            if len(lines)!=1:raise RuntimeError('Expected exactly one local GPU')
            values=lines[0].split(',')
            if len(values)!=4:raise RuntimeError('Invalid GPU telemetry row')
            for name,value in zip(('board_memory_mib','gpu_utilization_pct','board_power_w','temperature_c'),values):
                row[name]=float(value.strip())
                if not math.isfinite(row[name]):raise RuntimeError('Nonfinite GPU telemetry')
            p=subprocess.run(['nvidia-smi','--query-compute-apps=pid,used_gpu_memory','--format=csv,noheader,nounits'],
                                 capture_output=True,text=True,check=True,timeout=3)
            row['process_vram_mib']=0.;found=False
            for line in p.stdout.splitlines():
                parts=[v.strip() for v in line.split(',')]
                if len(parts)==2 and parts[0]==str(os.getpid()):
                    row['process_vram_mib']=float(parts[1]);found=True
                    if not math.isfinite(row['process_vram_mib']):raise RuntimeError('Process VRAM measurement unavailable')
            row['process_observed']=found
            if self.require_process.is_set() and not found:raise RuntimeError('CUDA process absent from VRAM monitor')
            self.samples.append(row)
            stream.write(json.dumps(row)+'\n')
            if time.monotonic()-last_flush>=3:stream.flush();last_flush=time.monotonic()
            self.ready.set()
            if row['rss_bytes']>self.ram_bytes or row['process_vram_mib']>self.process_vram_mib:
                raise RuntimeError('Declared RAM/VRAM budget exceeded')
            # Short interruptible sleep without continuous disk writes.
            for _ in range(10):
                if not self.running.is_set():return
                time.sleep(.1)
    def start(self):
        self.thread.start()
        if not self.ready.wait(timeout=8) or self.error:raise RuntimeError(self.error or 'Telemetry startup timeout')
    def close(self):
        self.running.clear()
        if self.thread.ident is not None:self.thread.join(timeout=8)
        if self.thread.is_alive():self.error='Telemetry thread did not stop'


def load_direct(torch,model_class,weights,device):
    """Same checkpoint config/state as upstream, allocating model and state on GPU.

    Avoids simultaneously retaining a full CPU model and CPU checkpoint. No dtype,
    model-config or inference-preset override; mismatch fails instead of proceeding.
    """
    checkpoint=torch.load(weights,map_location=device,weights_only=True)
    with torch.device(device):model=model_class(**checkpoint['model_config'])
    incompatible=model.load_state_dict(checkpoint['model'],strict=False)
    if incompatible.missing_keys or incompatible.unexpected_keys:
        raise RuntimeError(f'Checkpoint state mismatch: {incompatible}')
    del checkpoint
    return model.to(device).eval()


def validate_paths(contract):
    input_root=Path(contract['data_root']).resolve()
    expected_root=Path.home()/'home.codex/experimentos'/contract['project']
    output_root=Path(contract['output_root']).resolve()
    output=Path(contract['output']).resolve()
    if output_root!=expected_root.resolve() or output==output_root or not output.is_relative_to(output_root):
        raise ValueError('Output outside approved experiment root')
    if Path(contract['output']).exists():raise ValueError('Output already exists')
    for item in [contract['weights'],contract['lens'],*contract['frames']]:
        if not Path(item['file']).resolve().is_relative_to(input_root):raise ValueError('Input outside declared data root')
    return output


def board_wh(samples):
    total=0.
    for a,b in zip(samples,samples[1:]):
        if a.get('board_power_w') is not None and b.get('board_power_w') is not None:
            total+=(b['monotonic']-a['monotonic'])*(a['board_power_w']+b['board_power_w'])/2/3600
    return total


def run(contract_path,lock_path,preflight=False,contract_sha256=None):
    if contract_sha256 is None or sha(contract_path)!=contract_sha256:raise ValueError('Approved contract hash mismatch')
    contract=json.loads(contract_path.read_text());lock=json.loads(lock_path.read_text())
    tmp=Path.home()/'home.codex/tmp'
    if any(Path(os.environ.get(k,''))!=tmp for k in ('TMPDIR','TMP','TEMP')):raise ValueError('Authorized TMP variables required')
    if contract['model_id']!='Ruicheng/moge-2-vitl-normal' or len(contract['frames'])!=2:
        raise ValueError('Pilot scope changed')
    if contract['settings']!={'width':1024,'height':768,'views':9,'fov':80.,'resolution_level':9,'mixed_precision':True,'storage':'float32'}:
        raise ValueError('Quality settings changed')
    if not 0<contract['resources']['allocator_mib']<contract['resources']['vram_mib']<=10240:raise ValueError('Invalid GPU budget')
    if contract['resources']['ram_bytes']>4*1024**3 or contract['resources']['max_runs']!=1:raise ValueError('Pilot resource scope changed')
    output=validate_paths(contract)
    versions=check_lock(lock)
    for item in [contract['weights'],contract['lens'],*contract['frames']]:
        if sha(item['file'])!=item['sha256']:raise ValueError('Input hash mismatch: '+item['file'])
    if preflight:
        import torch
        if torch.cuda.is_initialized():raise RuntimeError('Preflight unexpectedly initialized CUDA')
        print(json.dumps({'status':'preflight_passed','cuda_initialized':torch.cuda.is_initialized(),'versions':versions},indent=2));return
    if os.environ.get('NEXO_GPU_PROJECT')!=contract['project']:raise RuntimeError('Submit through Nexo GPU dispatcher')
    import numpy as np
    import cv2
    import torch
    from moge.model.v2 import MoGeModel
    from scene3d_probe import run_frame,run_files,view_rays,VIEW_SETS
    output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();telemetry=Telemetry(contract['resources']['ram_bytes'],contract['resources']['vram_mib'],output/'resource-samples.jsonl')
    metrics={'status':'started','contract_sha256':sha(contract_path),'lock_sha256':sha(lock_path),
             'versions':versions,'source_frames':contract['frames'],'settings':contract['settings'],'views':[],'frames':[]}
    previous=signal.getsignal(signal.SIGTERM)
    def stop(signum,frame):raise InterruptedError('GPU pilot interrupted or declared budget exceeded')
    signal.signal(signal.SIGTERM,stop)
    try:
        telemetry.start();torch.set_num_threads(4);cv2.setNumThreads(4)
        if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable; CPU fallback is forbidden')
        device=torch.device('cuda:0');properties=torch.cuda.get_device_properties(device)
        telemetry.require_process.set()
        torch.cuda.set_per_process_memory_fraction(contract['resources']['allocator_mib']*1024**2/properties.total_memory,device)
        torch.cuda.reset_peak_memory_stats(device)
        metrics['device']={'name':properties.name,'total_memory_bytes':properties.total_memory,'torch_cuda':torch.version.cuda}
        load=time.monotonic();model=load_direct(torch,MoGeModel,contract['weights']['file'],device)
        torch.cuda.empty_cache();torch.cuda.synchronize()
        metrics['loader']='Checkpoint and constructor on CUDA; unchanged config/state/dtype, no missing/unexpected keys'
        metrics['load_seconds']=time.monotonic()-load;metrics['num_tokens_range']=list(model.num_tokens_range)
        class Measured:
            def infer(self,image,**kwargs):
                kwargs.update(resolution_level=9,use_fp16=True)
                begin=torch.cuda.Event(enable_timing=True);end=torch.cuda.Event(enable_timing=True)
                torch.cuda.synchronize();wall=time.monotonic();begin.record()
                result=model.infer(image,**kwargs);end.record();torch.cuda.synchronize()
                metrics['views'].append({'gpu_ms':begin.elapsed_time(end),'wall_seconds':time.monotonic()-wall,
                    'allocated_peak_bytes':torch.cuda.max_memory_allocated(),'reserved_peak_bytes':torch.cuda.max_memory_reserved()})
                return result
        lens=json.loads(Path(contract['lens']['file']).read_text());rays,fx=view_rays(1024,768,80.)
        args=SimpleNamespace(video=None,out=output,tag='gpu-vitl-max',device='cuda:0',fov=80.,width=1024,height=768,storage_dtype=np.float32)
        for frame in contract['frames']:
            rgb=cv2.cvtColor(cv2.imread(frame['file']),cv2.COLOR_BGR2RGB)
            if hashlib.sha256(rgb.tobytes()).hexdigest()!=frame['rgb_sha256']:raise ValueError('Decoded input RGB mismatch')
            before=time.monotonic();run_frame(args,Measured(),cv2,torch,lens,VIEW_SETS[9],rays,fx,frame['decoded_pts'],metrics['load_seconds'],frame=rgb)
            npz,_=run_files(output,args.tag,frame['decoded_pts'])
            with np.load(npz,allow_pickle=False) as arrays:
                points=arrays['centro_pts'];colors=arrays['centro_img'];mask=arrays['centro_mask']&np.isfinite(points).all(axis=-1)
                vertices=np.empty(int(mask.sum()),dtype=[('xyz','<f4',(3,)),('rgb','u1',(3,))])
                vertices['xyz']=points[mask];vertices['rgb']=colors[mask]
                header=('ply\nformat binary_little_endian 1.0\ncomment central-view visible surface; inferred model units\n'
                    f'element vertex {len(vertices)}\nproperty float x\nproperty float y\nproperty float z\n'
                    'property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n')
                with npz.with_suffix('.ply').open('xb',buffering=8<<20) as stream:stream.write(header.encode());stream.write(vertices.tobytes())
            metrics['frames'].append({'pts':frame['decoded_pts'],'wall_seconds':time.monotonic()-before})
        if telemetry.error:raise RuntimeError(telemetry.error)
        metrics['status']='completed'
    except BaseException as error:
        metrics['status']='interrupted' if isinstance(error,InterruptedError) else 'failed'
        metrics['error']=type(error).__name__+': '+str(error)
        raise
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        telemetry.close()
        if telemetry.error:
            metrics['status']='failed';metrics['monitor_error']=telemetry.error
        if not any(row.get('process_observed') for row in telemetry.samples):
            metrics['status']='failed';metrics['monitor_error']=telemetry.error or 'No measured process VRAM'
        metrics.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            process_wall_seconds=time.monotonic()-PROCESS_STARTED,
            cpu_user_seconds=resource.getrusage(resource.RUSAGE_SELF).ru_utime,cpu_system_seconds=resource.getrusage(resource.RUSAGE_SELF).ru_stime,
            samples=telemetry.samples,gpu_board_wh=board_wh(telemetry.samples),
            energy_scope='Sampled whole GPU board only; includes other processes; excludes CPU/system and no tariff assumed',
            resource_limit_note='PyTorch allocator capped; NVML process/RSS sampled, not kernel VRAM enforcement')
        try:
            metrics['cuda_peak_allocated_bytes']=torch.cuda.max_memory_allocated();metrics['cuda_peak_reserved_bytes']=torch.cuda.max_memory_reserved()
        except Exception:pass
        try:metrics['process_io']=Path('/proc/self/io').read_text()
        except OSError:pass
        metrics['files']=[{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in output.iterdir() if p.is_file()]
        with (output/'pilot-metrics.json').open('x') as stream:json.dump(metrics,stream,indent=2);stream.write('\n')
        signal.signal(signal.SIGTERM,previous)
        if metrics['status']=='failed' and not sys.exc_info()[0]:raise RuntimeError(metrics.get('monitor_error','Pilot failed'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract',type=Path,required=True);parser.add_argument('--lock',type=Path,required=True)
    parser.add_argument('--contract-sha256',required=True)
    parser.add_argument('--preflight',action='store_true');args=parser.parse_args()
    run(args.contract,args.lock,args.preflight,args.contract_sha256)
