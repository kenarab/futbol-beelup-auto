"""Bounded CPU motion experiment: three observed poses, one fixed anatomical rig.

This interpolates fitted model parameters, not recovered hidden body motion.
No image model or CUDA is invoked here. Source correspondence remains provisional.
"""
import argparse
import json
import math
import os
import resource
import signal
from pathlib import Path
import struct
import subprocess
import sys
import threading
import time


def read_sequence(path):
    data=path.read_bytes()
    if len(data)<36 or data[:8]!=b'MHRTSEQ1':raise ValueError('Sequence header')
    count=struct.unpack_from('<I',data,8)[0];camera=struct.unpack_from('<3d',data,12);offset=36;frames=[]
    if not 1<=count<=16:raise ValueError('Sequence bound')
    for _ in range(count):
        if offset+20>len(data):raise ValueError('Sequence truncated frame')
        pts,presentation,n=struct.unpack_from('<ddI',data,offset);offset+=20
        if not 0<=n<=28 or offset+n*316>len(data):raise ValueError('Sequence records')
        records=[data[offset+i*316:offset+(i+1)*316]for i in range(n)];offset+=n*316
        frames.append((pts,presentation,records))
    if offset!=len(data):raise ValueError('Sequence trailing bytes')
    return camera,frames


def prepare(args):
    import cv2
    import numpy as np
    camera,frames=read_sequence(args.sequence/'fit-sequence.bin')
    geometry=(args.sequence/'people-000.bin').read_bytes();offset=32;surfaces=[]
    for _ in frames:
        head=geometry[offset:offset+24];n=struct.unpack_from('<I',head,20)[0];offset+=24
        surfaces.append((head,[geometry[offset+i*1804:offset+(i+1)*1804]for i in range(n)]));offset+=n*1804
    if offset!=len(geometry):raise ValueError('Geometry length')
    middle=json.loads((args.middle/'metrics.json').read_text());anchor=np.array(middle['foot_world'][:2]);selected=[];last=anchor
    # The source ID fragments after a missing observation; preserve that uncertainty.
    for i,(pts,presentation,records)in enumerate(frames):
        candidates=[]
        for record in records:
            foot=np.array(struct.unpack_from('<3f',record,12))[:2];confidence=np.array(struct.unpack_from('<51f',record,40)).reshape(17,3)[5:,2]
            if (confidence>.35).sum()>=8:candidates.append((float(np.linalg.norm(foot-last)),record,foot))
        candidates.sort(key=lambda x:x[0]);chosen=None
        if candidates and candidates[0][0]<1.2 and(len(candidates)<2 or candidates[1][0]-candidates[0][0]>.35):
            _,chosen,last=candidates[0]
        selected.append(chosen)
    if not all(selected[i]is not None for i in (0,5,15)):raise ValueError('Ambiguous or missing motion key')
    args.output.mkdir(parents=True,exist_ok=False)
    cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(args.video),'-vf',"select='eq(n,2245)+eq(n,2250)+eq(n,2260)'",'-frames:v','3','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    raw=subprocess.run(cmd,capture_output=True,timeout=90,check=True).stdout
    if len(raw)!=3*1024*1024*3:raise ValueError('Three source keyframes required')
    keys=[]
    for j,i in enumerate((0,5,15)):
        pts,presentation,_=frames[i];record=selected[i];ident=struct.unpack_from('<I',record)[0];folder=args.output/f'key-{i:02}';folder.mkdir()
        (folder/'fit-targets.bin').write_bytes(b'MHRTGT01'+struct.pack('<Id3d',1,pts,*camera)+record)
        head,records=surfaces[i];surface=next(r for r in records if struct.unpack_from('<I',r)[0]==ident)
        h=bytearray(geometry[:32]);struct.pack_into('<2I',h,8,1,0);fh=bytearray(head);struct.pack_into('<I',fh,20,1)
        (folder/'people-000.bin').write_bytes(h+fh+surface)
        image=np.frombuffer(raw[j*1024*1024*3:(j+1)*1024*1024*3],np.uint8).reshape(1024,1024,3);cv2.imwrite(str(folder/'source.jpg'),image)
        keys.append({'sample_in_probe':i,'source_pts':pts,'presentation':presentation,'local_track_id':ident,'foot_world':list(struct.unpack_from('<3f',record,12)),'folder':str(folder)})
    receipt={'keys':keys,'provisional_correspondence':True,'method':'nearest ground position, distance and ambiguity gates; local IDs fragmented; not confirmed identity','missing_or_ambiguous_samples':[i for i,r in enumerate(selected)if r is None]}
    (args.output/'keys.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))


def bake(args):
    import numpy as np
    import torch
    sys.path.insert(0,str(args.source_code));from mhr import MHR
    torch.set_num_threads(2);start=time.monotonic();keys=json.loads(args.keys.read_text());fits=[np.load(p/'fit.npz',allow_pickle=False)for p in args.fits];metrics=[json.loads((p/'metrics.json').read_text())for p in args.fits]
    if len(fits)!=3 or any(m['status']!='completed'or m['joint_limit_violations']for m in metrics):raise ValueError('Three bounded fits with valid joints required')
    scale=float(np.exp(fits[1]['extra'][3]));poses=np.concatenate([f['pose']for f in fits]);extra=np.stack([f['extra']for f in fits]);extra[:,0]=np.unwrap(extra[:,0]);feet=np.array([m['foot_world']for m in metrics]);times=np.array([k['presentation']for k in keys['keys']]);times-=times[0]
    if not np.allclose(np.exp(extra[:,3]),scale,rtol=1e-5):raise ValueError('Body scale changed between motion keys')
    model=MHR.from_files(folder=args.assets,device='cpu',lod=1,wants_pose_correctives=False).eval();model.requires_grad_(False);names=model.character_torch.skeleton.joint_names;fi=[names.index(n)for n in ('l_foot','r_foot','l_ball','r_ball')];conversion=torch.tensor([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
    args.output.mkdir(parents=True,exist_ok=False);all_v=[];shifts=[];limb_lengths=[];pairs=[(names.index(a),names.index(b))for a,b in [('l_uparm','l_lowarm'),('l_lowarm','l_wrist'),('r_uparm','r_lowarm'),('r_lowarm','r_wrist'),('l_upleg','l_lowleg'),('l_lowleg','l_foot'),('r_upleg','r_lowleg'),('r_lowleg','r_foot')]]
    with torch.no_grad():
        for frame in range(75):
            t=frame/25*times[-1]/(74/25);p=torch.tensor(np.array([np.interp(t,times,poses[:,k])for k in range(204)]),dtype=torch.float32)[None];e=np.array([np.interp(t,times,extra[:,k])for k in range(4)]);foot=np.array([np.interp(t,times,feet[:,k])for k in range(3)])
            verts,skel=model(torch.zeros(1,45),p,None,apply_correctives=False);joints=skel[0,:,:3]@conversion.T/100*scale;center=joints[fi,:2].mean(0);bottom=joints[fi,2].min();a=e[0];rotation=torch.tensor([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]],dtype=torch.float32)
            v=(verts[0]@conversion.T/100*scale-torch.cat((center,bottom[None])))@rotation.T+torch.tensor(foot+[e[1],e[2],.05],dtype=torch.float32);shift=max(0,.01-float(v[:,2].min()));v[:,2]+=shift;shifts.append(shift);all_v.append(v.numpy())
            limb_lengths.append([float(torch.linalg.vector_norm(joints[a]-joints[b]))for a,b in pairs])
            if time.monotonic()-start>600:raise TimeoutError('Motion bake600s')
    if torch.cuda.is_initialized():raise RuntimeError('Unexpected CUDA')
    chunks=[]
    for block in range(3):
        path=args.output/f'motion-{block:02}.bin'
        with path.open('xb',buffering=4<<20)as f:
            f.write(b'MHRANM01'+struct.pack('<IIId',25,len(all_v[0]),block*25,25))
            for i in range(block*25,(block+1)*25):f.write(struct.pack('<d',i/25));f.write(all_v[i].astype('<f4').tobytes())
        chunks.append(path.name)
    lengths=np.asarray(limb_lengths);result={'status':'completed','frames':75,'fps':25,'duration':3,'keys':keys,'observed_key_count':3,'mesh_vertices':len(all_v[0]),'fixed_scale':scale,'maximum_bone_length_range_m':float(np.ptp(lengths,axis=0).max()),'maximum_floor_shift_m':max(shifts),'pose_interpolation':'linear bounded rig parameters, fixed neutral shape and scale; not observed25Hz motion','contact':'minimum mesh vertex raised to1cm; plantar contact not validated','correspondence':'provisional spatial association across fragmented tracks; not confirmed identity','cuda_initialized':False,'wall_seconds':time.monotonic()-start,'chunks':chunks,'key_metrics':[{k:m[k]for k in ('source_pts','joint_rms_fraction','model_silhouette_iou','joint_limit_violations')}for m in metrics],'process_io':Path('/proc/self/io').read_text()}
    result['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    (args.output/'metrics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ('keys','process_io')}))


def bounded(args):
    root=Path.home()/'home.codex/experimentos/futbol-beelup-auto';out=args.output.resolve()
    if args.output.exists()or out==root.resolve()or not out.is_relative_to(root.resolve()):raise ValueError('New experiment output required')
    stop=threading.Event();started=time.monotonic()
    def interrupt(signum,frame):raise RuntimeError('CPU motion resource guard')
    previous=signal.signal(signal.SIGTERM,interrupt)
    def monitor():
        while not stop.wait(.5):
            try:rss=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
            except Exception:os.kill(os.getpid(),signal.SIGTERM);return
            if rss>int(2.25*2**30)or time.monotonic()-started>600:os.kill(os.getpid(),signal.SIGTERM);return
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    try:prepare(args)if args.command=='prepare'else bake(args)
    finally:stop.set();thread.join(timeout=2);signal.signal(signal.SIGTERM,previous)


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True);a=sub.add_parser('prepare');a.add_argument('--sequence',type=Path,required=True);a.add_argument('--middle',type=Path,required=True);a.add_argument('--video',type=Path,required=True);a.add_argument('--output',type=Path,required=True);b=sub.add_parser('bake');b.add_argument('--keys',type=Path,required=True);b.add_argument('--fits',type=Path,nargs=3,required=True);b.add_argument('--assets',type=Path,required=True);b.add_argument('--source-code',type=Path,required=True);b.add_argument('--output',type=Path,required=True);args=p.parse_args();bounded(args)
