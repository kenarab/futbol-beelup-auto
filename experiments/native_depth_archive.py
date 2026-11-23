"""CPU adapter: measure a lossless native-ray archive of the two GPU pilot frames."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import resource
import shutil
import struct
import subprocess
import time

import cv2
import numpy as np
from optical_sweep import VIEWS,digest

def read_depth(path):
    raw=path.read_bytes()
    if raw[:8]!=b'FSDEP001':raise ValueError('Invalid native-depth magic')
    nf,grid=struct.unpack_from('<2I',raw,8)
    if (nf,grid)!=(2,1024) or len(raw)!=144+nf*(8+grid*grid*5):raise ValueError('Invalid native-depth dimensions/length')
    header=np.array(struct.unpack_from('<16d',raw,16))
    if not np.isfinite(header).all() or header[-1]<=0:raise ValueError('Invalid lens/basis/reference')
    frames=[];offset=144;n=grid*grid
    for _ in range(nf):
        pts=struct.unpack_from('<d',raw,offset)[0];offset+=8
        depth=np.frombuffer(raw,dtype='<f4',count=n,offset=offset).reshape(grid,grid);offset+=n*4
        votes=np.frombuffer(raw,dtype='u1',count=n,offset=offset).reshape(grid,grid);offset+=n
        valid=np.isfinite(depth)
        if not np.isfinite(pts) or (depth[valid]<=0).any() or (votes>9).any() or not np.array_equal(valid,votes>0):raise ValueError('Invalid depth/vote/PTS')
        frames.append((pts,depth,votes))
    return raw,frames

def run(source,lens_file,engine,out):
    start=time.monotonic();approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong output root')
    m=json.loads((source/'pilot-metrics.json').read_text())
    if m['status']!='completed' or len(m['source_frames'])!=2 or len(m['views'])!=18:raise ValueError('Need completed exact pilot')
    for item in m['files']:
        if digest(source/item['name'])!=item['sha256']:raise ValueError('Pilot output hash changed')
    out.mkdir(parents=True,exist_ok=False);lens=json.loads(lens_file.read_text());params=lens['params']
    matrices=None;block=out/'fusion-input.bin'
    with block.open('xb',buffering=8<<20) as stream:
        stream.write(b'FSWEEP02'+struct.pack('<6I',2,9,1024,768,1024,2))
        stream.write(struct.pack('<7d',*(params[k] for k in ('cx','cy','f','k1','k2')),lens['circle_radius'],80.))
        for frame in m['source_frames']:
            pts=frame['decoded_pts'];p=source/f'rot-gpu-vitl-max-{pts:g}.npz'
            with np.load(p,allow_pickle=False) as a:
                current=[a[f'{v}_R'] for v in VIEWS]
                if matrices is None:
                    matrices=current
                    for r in matrices:stream.write(np.asarray(r,dtype='<f8').tobytes())
                elif not all(np.allclose(x,y,atol=1e-12) for x,y in zip(current,matrices)):raise ValueError('Rotations changed')
                stream.write(struct.pack('<d',pts))
                for v in VIEWS:
                    xyz=a[v+'_pts'];mask=a[v+'_mask'];rgb=a[v+'_img']
                    if xyz.shape!=(768,1024,3) or xyz.dtype!=np.float32:raise ValueError('Input quality changed')
                    stream.write(np.linalg.norm(xyz,axis=-1).astype('<f4').tobytes())
                    stream.write(mask.astype('u1').tobytes());stream.write(rgb.tobytes())
    before=time.monotonic()
    subprocess.run([str(engine),str(block),str(out/'engine'),'--dense-depth'],check=True,capture_output=True,timeout=300)
    fusion_seconds=time.monotonic()-before
    raw_path=out/'engine/depth.bin';raw,frames=read_depth(raw_path)
    if [f[0] for f in frames]!=[f['decoded_pts'] for f in m['source_frames']]:raise ValueError('PTS changed')
    compressed=out/'native-depth.bin.gz';before=time.monotonic()
    with compressed.open('xb',buffering=8<<20) as target:
        with gzip.GzipFile(filename='',fileobj=target,mode='wb',compresslevel=6,mtime=0) as stream:stream.write(raw)
    compression_seconds=time.monotonic()-before
    if gzip.decompress(compressed.read_bytes())!=raw:raise ValueError('Lossless roundtrip failed')
    all_valid=np.concatenate([d[np.isfinite(d)] for _,d,_ in frames]);lo,hi=np.percentile(all_valid,[5,95])
    images=[]
    def save(name,image):
        ok,b=cv2.imencode('.jpg',image)
        if not ok:raise ValueError('Image encode failed')
        p=out/name
        with p.open('xb',buffering=1<<20) as stream:stream.write(b.tobytes())
        images.append({'name':name,'bytes':p.stat().st_size,'sha256':digest(p),'mime':'image/jpeg'})
    for index,((pts,d,votes),item) in enumerate(zip(frames,m['source_frames'])):
        value=np.nan_to_num(np.clip((d-lo)/(hi-lo),0,1),nan=0.)
        image=cv2.applyColorMap((value*255).astype('u1'),cv2.COLORMAP_TURBO);image[~np.isfinite(d)]=[15,20,15]
        save(f'depth-{index}.jpg',image);save(f'source-{index}.jpg',cv2.imread(item['file']))
    warm=sum(v['wall_seconds'] for v in m['views'][9:]);nominal=22500
    stats={'status':'completed','pilot_source':str(source),'pilot_metrics_sha256':digest(source/'pilot-metrics.json'),
           'format':'FSDEP001+gzip, native1024square rays,FP32 radial depth,u8 contributor counts; original source RGB referenced',
           'frames':[{'pts':pts,'finite_pixels':int(np.isfinite(d).sum()),'multi_view_pixels':int((votes>1).sum())} for pts,d,votes in frames],
           'raw_bytes':len(raw),'gzip_bytes':compressed.stat().st_size,'gzip_sha256':digest(compressed),'roundtrip':'byte-identical',
           'fusion_seconds':fusion_seconds,'compression_seconds':compression_seconds,'wall_seconds':time.monotonic()-start,
           'peak_adapter_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
           'engine_metrics':json.loads((out/'engine/metrics.json').read_text()),'engine_io':(out/'engine/engine-io.txt').read_text(),
           'adapter_io':Path('/proc/self/io').read_text(),'engine_sha256':digest(engine),
           'code_sha256':{p.name:digest(p) for p in (Path(__file__),Path(__file__).with_name('ray_sweep_engine.rs'))},
           'lens_sha256':digest(lens_file),'images':images,
           'nominal_15min_25fps':{'frames':nominal,'depth_gzip_GB':compressed.stat().st_size/2*nominal/1e9,
               'inference_hours':warm*nominal/3600,'fusion_hours':fusion_seconds/2*nominal/3600,'gzip_hours':compression_seconds/2*nominal/3600},
           'limits':'Extrapolated from2frames; original video/metadata extra; frozen alignment/temporal3D accuracy/shadows unvalidated; no full campaign.'}
    (out/'archive-summary.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(json.dumps(stats))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','lens','engine','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();cv2.setNumThreads(2);run(a.source,a.lens,a.engine,a.output)
