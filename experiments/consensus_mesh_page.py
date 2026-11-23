"""Package existing Rust consensus meshes and illustrated source appearance; CPU only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import time

import cv2
import numpy as np
from scene3d_page import VENDOR, vendor_script


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def inspect_chunk(path):
    data=path.read_bytes()
    if data[:8]!=b'MSHSEQ01' or len(data)>8<<20:raise ValueError('Mesh chunk magic/size')
    count,n,side=struct.unpack_from('<3I',data,8)
    ref=struct.unpack_from('<d',data,20)[0]
    basis=np.array(struct.unpack_from('<9d',data,28)).reshape(3,3)
    if (count,n,side)!=(4,65536,256) or not np.isfinite(ref) or ref<=0 or not np.allclose(basis@basis.T,np.eye(3),atol=1e-5):
        raise ValueError('Mesh header')
    frames=[];offset=100
    for _ in range(count):
        pts,ni=struct.unpack_from('<dI',data,offset);offset+=12
        if not np.isfinite(pts) or ni%3 or not 0<ni<=255*255*6:raise ValueError('Frame header')
        positions=np.frombuffer(data,dtype='<f4',count=n*3,offset=offset).reshape(n,3);offset+=n*12
        indices=np.frombuffer(data,dtype='<u2',count=ni,offset=offset);offset+=ni*2
        if not np.isfinite(positions).all() or indices.max()>=n:raise ValueError('Invalid mesh coordinates/indices')
        used=positions[np.unique(indices)]
        if not (np.ptp(used,axis=0)>.01).all():raise ValueError('Degenerate mesh')
        frames.append({'pts':pts,'triangles':ni//3,'extent':np.ptp(used,axis=0).tolist()})
    if offset!=len(data):raise ValueError('Mesh trailing/truncated data')
    return {'frames':frames,'basis':basis.tolist(),'reference':ref}


def build(source,vendor,output):
    started=time.monotonic();cv2.setNumThreads(2)
    output.mkdir(parents=True,exist_ok=False)
    chunks=[];frames=[];basis=None
    for index in range(25):
        p=source/f'mesh-{index:03d}.bin';meta=inspect_chunk(p)
        if basis is not None and meta['basis']!=basis:raise ValueError('Changing basis')
        basis=meta['basis'];frames.extend(meta['frames'])
        shutil.copyfile(p,output/p.name)
        chunks.append({'file':p.name,'bytes':p.stat().st_size,'sha256':digest(p)})
    times=[f['pts'] for f in frames]
    if len(times)!=100 or not all(a<b for a,b in zip(times,times[1:])) or not 937.99<times[0]<938.05 or not 941.9<times[-1]<942:
        raise ValueError('Accepted source times changed')
    raw=source/'texture.rgb'
    if raw.stat().st_size!=100*512*512*3:raise ValueError('Appearance length')
    images=np.memmap(raw,dtype='u1',mode='r',shape=(100,512,512,3))
    command=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','512x512','-r','25','-i','pipe:0',
        '-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(output/'appearance.mp4')]
    encoder=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        for rgb in images:
            styled=cv2.stylization(np.asarray(rgb),sigma_s=40,sigma_r=.25)
            encoder.stdin.write(styled.tobytes())
        encoder.stdin.close()
        if encoder.wait(timeout=120):raise RuntimeError(encoder.stderr.read().decode(errors='replace'))
    finally:
        if encoder.poll() is None:encoder.kill();encoder.wait()
    for name in VENDOR:
        vendor_script(vendor,name);shutil.copyfile(vendor/name,output/name)
    config={'chunks':chunks,'frames':frames,'basis':basis,'fps':25,'n':65536,'side':256}
    template=Path(__file__).with_name('consensus_mesh_viewer.js').read_text()
    (output/'viewer.js').write_text('const CONFIG='+json.dumps(config)+';\n'+template)
    shutil.copyfile(Path(__file__).with_name('consensus_mesh_viewer.html'),output/'index.html')
    mime={'.html':'text/html','.js':'text/javascript','.bin':'application/octet-stream','.mp4':'video/mp4'}
    files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':digest(p),'mime':mime[p.suffix]}for p in sorted(output.iterdir())]
    if any(f['bytes']>8<<20 for f in files):raise ValueError('Nexo per-file maximum')
    manifest={'schema':'futbol-consensus-mesh/1','entrypoint':'index.html','files':files,
        'interactive':{'scripts':['three.min.js','OrbitControls.js','viewer.js'],'binaries':[c['file']for c in chunks]},
        'source':{'cache_sha256':'296829396f76cbbfe23511c2d960f876cc67cae054c8a7eddbf2d7c7826ba686','frames':100,'source_pts':[times[0],times[-1]],'geometry_depth_keys':8,'geometry_interpolation':'accepted fixed-ray replay; no new inference','shadow_metrics_sha256':digest(source/'shadow-metrics.json')},
        'binary_format':{'endianness':'little','magic':'MSHSEQ01','header_bytes':100,'header':'magic8,frames:u32,vertices:u32,side:u32,reference:f64,basis:9f64','frame':'pts:f64,index_count:u32,positions:65536*3f32,indices:index_count*u16','uv':'source x=2*column,y=2*row in512 square; u=(x+.5)/512,v=1-(y+.5)/512','coordinates':'source camera transformed x,-y,-z; divided by a single inherited reference radius','units':'relative inferred model units, not meters'},
        'client_limits':{'resident_geometry':1,'resident_chunks':2,'mesh_data_target_bytes':32<<20,'excludes':'browser base, decoder and WebGL driver; not total process memory'},
        'limitations':['Four seconds before reported kickoff; not the requested full900s consensus reconstruction.','Observed surface mesh with inferred/interpolated depth; no unseen backs or complete bodies.','Teams/tracks unvalidated; yellow belongs to Negro, another woman belongs to Negro but is unidentified; ten active players/five per side is a consistency rule, not an automatic assignment.','Protected color-only shadow reduction remains partial; segmentation not manually validated.'],
        'elapsed_packaging_seconds':time.monotonic()-started}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'output':str(output),'bytes':sum(f['bytes']for f in files),'frames':len(frames),'triangles_min':min(f['triangles']for f in frames),'triangles_max':max(f['triangles']for f in frames),'seconds':time.monotonic()-started}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--vendor',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();build(args.source,args.vendor,args.output)
