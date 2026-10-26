"""Bounded three-still order comparison; CUDA execution requires Nexo dispatch."""
import sys
sys.dont_write_bytecode = True
import time
PROCESS_STARTED = time.monotonic()
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import tempfile
import numpy as np
from wide_projection_review import focal_for, inverse_plane

ROOT = Path(__file__).resolve().parents[1]
TMP = Path.home()/'home.codex/tmp'
PROFILE = 'futbol-pannini-roi-order-v1'
STOP = False


class Cancelled(Exception):
    pass


def check(deadline):
    if STOP: raise Cancelled('SIGTERM/SIGINT requested')
    if time.monotonic() >= deadline: raise TimeoutError('Worker wall budget exhausted')


def stop_handler(*_):
    global STOP
    STOP = True


def complete(report,guard):
    guard()
    report['status']='completed'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(dir=TMP, mode='w', delete=False) as handle:
        json.dump(value, handle, indent=2);handle.write('\n');handle.flush();os.fsync(handle.fileno())
        name=handle.name
    os.replace(name,path)


def tile_jobs(width,height,roi,core=256,context=32):
    rx,ry,rw,rh=roi
    if not (0<=rx<rx+rw<=width and 0<=ry<ry+rh<=height): raise ValueError('ROI outside canvas')
    for y in range(0,height,core):
        for x in range(0,width,core):
            x1,y1=min(x+core,width),min(y+core,height)
            a,b,c,d=max(x,rx),max(y,ry),min(x1,rx+rw),min(y1,ry+rh)
            if a>=c or b>=d: continue
            padded=(max(0,x-context),max(0,y-context),min(width,x1+context),min(height,y1+context))
            yield padded,(a,b,c,d)


def sr_region(width,height,roi,reader,infer,guard):
    rx,ry,rw,rh=roi
    result=np.empty((rh*2,rw*2,3),dtype=np.uint8);count=pixels=0
    for padded,intersection in tile_jobs(width,height,roi):
        guard();left,top,right,bottom=padded
        tile=reader(padded);value=infer(tile);guard()
        if value.shape!=((bottom-top)*2,(right-left)*2,3):raise ValueError('Unexpected native model scale')
        a,b,c,d=intersection
        result[(b-ry)*2:(d-ry)*2,(a-rx)*2:(c-rx)*2]=value[(b-top)*2:(d-top)*2,(a-left)*2:(c-left)*2]
        count+=1;pixels+=tile.shape[0]*tile.shape[1]
    return result,dict(tiles=count,model_input_pixels_with_repeated_context=pixels)


def view_maps(frame,roi,scale=1):
    rx,ry,rw,rh=roi
    yy,xx=np.mgrid[:rh*scale,:rw*scale]
    # Pixel-center conversion preserves the same viewport at native and2x grids.
    x=rx+(xx+.5)/scale-.5;y=ry+(yy+.5)/scale-.5
    f=focal_for(1280,138,1)
    camera=inverse_plane((x-640)/f,(y-100)/f,1)
    rays=camera@frame.T;radial=np.linalg.norm(rays[...,:2],axis=-1)
    theta=np.arctan2(radial,rays[...,2])
    factor=np.divide(363*theta,radial,out=np.full_like(radial,363.),where=radial>1e-12)
    source=rays[...,:2]*factor[...,None]+512
    return source[...,0].astype('float32'),source[...,1].astype('float32')


def raw_box(mx,my,context=34):
    low=np.maximum(0,np.floor([mx.min()-context,my.min()-context]).astype(int)//2*2)
    high=np.minimum(1024,(np.ceil([mx.max()+context+1,my.max()+context+1]).astype(int)+1)//2*2)
    if np.any(high<=low):raise ValueError('No source support')
    return tuple(int(v) for v in [*low,*high])


def verify_environment(lock):
    if sys.version.split()[0]!=lock['python']:raise ValueError('Python version drift')
    sys.path.insert(0,lock['isolated_package_root'])
    actual={name:importlib.metadata.version(name) for name in lock['versions']}
    if actual!=lock['versions']:raise ValueError('Environment version drift')
    for path,digest in lock['distribution_metadata_sha256'].items():
        if sha(path)!=digest:raise ValueError('Environment metadata changed')
    return actual


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    os.environ.update(TMPDIR=str(TMP),TMP=str(TMP),TEMP=str(TMP),PYTHONDONTWRITEBYTECODE='1',
        npm_config_cache=str(TMP/'npm-cache'),TORCH_HOME=str(TMP/'torch-cache'),XDG_CACHE_HOME=str(TMP/'xdg-cache'))
    signal.signal(signal.SIGTERM,stop_handler);signal.signal(signal.SIGINT,stop_handler)
    started=PROCESS_STARTED;deadline=started+580
    check(deadline)
    config=json.loads((ROOT/'experiments/configs/pannini-roi-order-20261025.json').read_text())
    lock=json.loads((ROOT/'experiments/configs/pannini-roi-environment.json').read_text())
    versions=verify_environment(lock)
    if len(config['frames'])!=3 or config['roi']!=[320,140,640,360]:raise ValueError('Pilot bounds changed')
    for path,digest in config['input_hashes'].items():
        check(deadline)
        if sha(path)!=digest:raise ValueError('Input/checkpoint hash mismatch: '+path)
    if args.check:
        print(json.dumps(dict(status='validated_cpu_only',versions=versions,frames=len(config['frames']),gpu_initialized=False)));return
    if (os.environ.get('NEXO_GPU_PROJECT')!='futbol-beelup-auto' or os.environ.get('NEXO_GPU_PROFILE')!=PROFILE
            or not os.environ.get('NEXO_GPU_REQUEST_ID')):parser.error('Submit this reviewed worker through Nexo')
    import re
    request=os.environ['NEXO_GPU_REQUEST_ID']
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',request):parser.error('Invalid request ID')
    torch=None
    out=Path(config['output_parent'])/request;out.mkdir(exist_ok=False,parents=True)
    if out.stat().st_dev!=TMP.stat().st_dev:raise ValueError('Atomic checkpoint staging requires same filesystem')
    report=dict(status='running',request=request,profile=PROFILE,versions=versions,config=config,
        methods=[],device='cuda:0',geometry_interpolation='grid_sample bicubic FP32 align_corners=False zeros',
        tiling='global256 cores/context32 for projected A/B; raw-grid cores/context32 for C',errors=[])
    progress=out/'run.json';atomic_json(progress,report)
    def guard():check(deadline)
    def save(name,image):
        guard();path=out/name
        temporary=TMP/(request+'-'+name)
        if temporary.exists():raise ValueError('Reserved image staging path already exists')
        if not cv2.imwrite(str(temporary),image):raise OSError('PNG write failed')
        os.replace(temporary,path)
        return dict(file=name,sha256=sha(path),bytes=path.stat().st_size)
    try:
        guard()
        import cv2
        import torch
        from spandrel import ImageModelDescriptor,ModelLoader
        torch.set_num_threads(2);cv2.setNumThreads(2)
        guard()
        if not torch.cuda.is_available():raise RuntimeError('CUDA0 unavailable; no fallback')
        report['gpu']=torch.cuda.get_device_name(0)
        torch.cuda.set_per_process_memory_fraction(min(1.,2304*1024**2/torch.cuda.get_device_properties(0).total_memory),0)
        before=time.monotonic();model=ModelLoader().load_from_file(config['weights'])
        if not isinstance(model,ImageModelDescriptor) or model.scale!=2 or not model.supports_half:
            raise ValueError('Expected native x2plus with FP16 support')
        model=model.to(device='cuda:0').half().eval();torch.cuda.synchronize()
        report['model_load_seconds']=time.monotonic()-before
        guard()
        torch.cuda.reset_peak_memory_stats()
        frame=np.array(config['basis_columns']);roi=tuple(config['roi']);rx,ry,rw,rh=roi
        full_mx,full_my=view_maps(frame,(0,0,1280,720))
        high_mx,high_my=view_maps(frame,roi,2);box=raw_box(high_mx,high_my)
        report['raw_support_box_xyxy']=box
        def remap(image,mx,my):
            guard();h,w=image.shape[:2]
            source=torch.from_numpy(image.copy()).permute(2,0,1).unsqueeze(0).to('cuda:0',dtype=torch.float32)/255
            grid=np.stack([(mx+.5)*2/w-1,(my+.5)*2/h-1],axis=-1)
            field=torch.from_numpy(grid).unsqueeze(0).to('cuda:0',dtype=torch.float32)
            with torch.inference_mode():value=torch.nn.functional.grid_sample(source,field,mode='bicubic',padding_mode='zeros',align_corners=False)
            if not torch.isfinite(value).all():raise FloatingPointError('Non-finite geometric output')
            return value.clamp(0,1).mul(255).round().byte()[0].permute(1,2,0).cpu().numpy()
        def infer(tile):
            guard();tensor=torch.from_numpy(tile[:,:,::-1].copy()).permute(2,0,1).unsqueeze(0).to('cuda:0',dtype=torch.float16)/255
            with torch.inference_mode():value=model(tensor)
            if not torch.isfinite(value).all():raise FloatingPointError('Non-finite model output')
            return value.clamp(0,1).mul(255).round().byte()[0].permute(1,2,0).flip(2).cpu().numpy()
        for selected in config['frames']:
            guard();read_started=time.monotonic();image=cv2.imread(selected['path'])
            read_seconds=time.monotonic()-read_started
            if image is None or image.shape!=(1024,1024,3):raise ValueError('Unexpected source frame')
            outputs={};prefix=selected['name'];record=dict(frame=prefix,source_pts=selected['actual_media_pts'],source_read_seconds=read_seconds,methods=[])
            report['methods'].append(record)
            # Non-neural reference and exact native viewport, separate from SR results.
            tick=time.monotonic();native=remap(image,full_mx[ry:ry+rh,rx:rx+rw],full_my[ry:ry+rh,rx:rx+rw])
            record['native']=save(prefix+'-native.png',native)
            record['interpolation_reference']=save(prefix+'-lanczos.png',cv2.resize(native,(rw*2,rh*2),interpolation=cv2.INTER_LANCZOS4))
            record['reference_seconds']=time.monotonic()-tick
            for method in ('full_then_crop','roi_then_upscale','raw_upscale_then_pannini'):
                guard();tick=time.monotonic();geometry_seconds=[0.]
                def project_piece(padded):
                    left,top,right,bottom=padded;begin=time.monotonic()
                    piece=remap(image,full_mx[top:bottom,left:right],full_my[top:bottom,left:right])
                    geometry_seconds[0]+=time.monotonic()-begin;return piece
                if method=='full_then_crop':
                    panorama=project_piece((0,0,1280,720))
                    result,stats=sr_region(1280,720,(0,0,1280,720),lambda b:panorama[b[1]:b[3],b[0]:b[2]],infer,guard)
                    result=result[ry*2:(ry+rh)*2,rx*2:(rx+rw)*2].copy();del panorama
                elif method=='roi_then_upscale':
                    result,stats=sr_region(1280,720,roi,project_piece,infer,guard)
                else:
                    left,top,right,bottom=box;raw=image[top:bottom,left:right]
                    enhanced,stats=sr_region(right-left,bottom-top,(0,0,right-left,bottom-top),lambda b:raw[b[1]:b[3],b[0]:b[2]],infer,guard)
                    begin=time.monotonic();result=remap(enhanced,(high_mx-left)*2+.5,(high_my-top)*2+.5)
                    geometry_seconds[0]+=time.monotonic()-begin;del enhanced
                elapsed=time.monotonic()-tick
                outputs[method]=result
                item=dict(method=method,pipeline_seconds=elapsed,geometry_seconds=geometry_seconds[0],
                    inference_transfer_stitch_seconds=elapsed-geometry_seconds[0],**stats)
                write_started=time.monotonic();item['output']=save(prefix+'-'+method+'.png',result)
                item['output_write_seconds']=time.monotonic()-write_started
                record['methods'].append(item);report['elapsed_seconds']=time.monotonic()-started;atomic_json(progress,report)
                print(prefix+' '+method+' '+str(round(elapsed,3))+'s',flush=True)
            a=outputs['full_then_crop'].astype('int16');b=outputs['roi_then_upscale'].astype('int16')
            record['A_B_difference']=dict(max_abs=int(np.abs(a-b).max()),mean_abs=float(np.abs(a-b).mean()),equal_fraction=float((a==b).mean()))
            atomic_json(progress,report)
        complete(report,guard)
    except (Cancelled,TimeoutError) as error:
        report['status']='cancelled' if isinstance(error,Cancelled) else 'budget_exhausted';report['errors'].append(str(error))
    except Exception as error:
        report['status']='failed';report['errors'].append(type(error).__name__+': '+str(error))
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        report['peak_rss_kib']=__import__('resource').getrusage(__import__('resource').RUSAGE_SELF).ru_maxrss
        if torch is not None and torch.cuda.is_initialized():
            report['cuda_peak_allocated_bytes']=torch.cuda.max_memory_allocated();report['cuda_peak_reserved_bytes']=torch.cuda.max_memory_reserved()
        atomic_json(progress,report)
    if report['status']!='completed':raise SystemExit(2)


if __name__=='__main__':main()
