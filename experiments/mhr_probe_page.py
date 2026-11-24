"""Flat local anatomical fit report; distinguishes one-frame fit from full-window work."""
import argparse,hashlib,json,shutil,struct
from pathlib import Path
import numpy as np
import cv2
from scene3d_page import VENDOR,vendor_script
from scene3d_probe import view_rays,remap_maps

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(fit,scene,vendor,out,motion=None):
    m=json.loads((fit/'metrics.json').read_text())
    if m['status']!='completed'or m['cuda_initialized']:raise ValueError('Need completed CPU fit')
    data=(fit/'body.bin').read_bytes();n,ni,pts=struct.unpack_from('<IId',data,8)
    if data[:8]!=b'MHRFIT01'or len(data)!=24+n*15+ni*2:raise ValueError('Mesh format')
    v=np.frombuffer(data,dtype='<f4',count=n*3,offset=24).reshape(n,3)
    out.mkdir(parents=True,exist_ok=False)
    for name in ('body.bin','source.jpg','reprojection.jpg'):shutil.copyfile(fit/name,out/name)
    for name in VENDOR:vendor_script(vendor,name);shutil.copyfile(vendor/name,out/name)
    s=json.loads(scene.read_text());config={'n':n,'indices':ni,'bytes':len(data),'sha256':sha(fit/'body.bin'),'camera':s['camera_world'],'center':((v.min(0)+v.max(0))/2).tolist(),'height':float(np.ptp(v[:,2])),'metrics':{k:m.get(k)for k in ('source_pts','joint_rms_fraction','model_silhouette_iou','visible_joint_count','body_height_m','wall_seconds','peak_rss_bytes')}}
    motion_files=[]
    if motion is not None:
        mm=json.loads((motion/'metrics.json').read_text())
        if mm['status']!='completed'or mm['cuda_initialized']or mm['frames']!=75:raise ValueError('Completed CPU motion required')
        for name in mm['chunks']:
            p=motion/name
            if p.name!=name or p.stat().st_size>8<<20:raise ValueError('Motion chunk bound')
            shutil.copyfile(p,out/name);motion_files.append({'file':name,'bytes':p.stat().st_size,'sha256':sha(p)})
            raw=p.read_bytes();count,nv=struct.unpack_from('<2I',raw,8)
            if raw[:8]!=b'MHRANM01'or count!=25 or nv!=n or len(raw)!=28+count*(8+nv*12):raise ValueError('Motion geometry shape')
            for k in range(count):
                xyz=np.frombuffer(raw,dtype='<f4',count=nv*3,offset=28+k*(8+nv*12)+8).reshape(nv,3)
                if not np.isfinite(xyz).all():raise ValueError('Motion finite coordinates')
                v=np.concatenate((np.array([v.min(0),v.max(0)]),np.array([xyz.min(0),xyz.max(0)])))
        config['center']=((v.min(0)+v.max(0))/2).tolist();config['framing_span']=float(np.ptp(v,axis=0).max())
        config['motion']={'chunks':motion_files,'frames':75,'fps':25,'duration':3,'metrics':{k:mm[k]for k in ('maximum_bone_length_range_m','maximum_floor_shift_m','observed_key_count','key_metrics','correspondence')}}
    fit_data=np.load(fit/'fit.npz',allow_pickle=False);kp=fit_data['target_joints'];seen=kp[kp[:,2]>.15,:2];a=np.floor(seen.min(0)-[20,30]).astype(int);b=np.ceil(seen.max(0)+[20,20]).astype(int);a=np.maximum(a,[0,0]);b=np.minimum(b,[1024,768])
    r=np.asarray(s['world_to_source_camera'])@fit_data['view'].T;rays,_=view_rays(1024,768,80);mx,my,_=remap_maps(s['lens'],r,rays);original=cv2.remap(cv2.imread(str(fit/'source.jpg')),mx,my,cv2.INTER_LINEAR)
    cv2.imwrite(str(out/'source-crop.jpg'),original[a[1]:b[1],a[0]:b[0]])
    overlay=cv2.imread(str(fit/'reprojection.jpg'));cv2.imwrite(str(out/'reprojection-crop.jpg'),overlay[a[1]:b[1],a[0]:b[0]])
    (out/'viewer.js').write_text('const CONFIG='+json.dumps(config)+';\n'+Path(__file__).with_name('mhr_probe_viewer.js').read_text())
    shutil.copyfile(Path(__file__).with_name('mhr_probe_viewer.html'),out/'index.html')
    # The actual official model license is supplied independently of model weights.
    license_file=Path.home()/'home.codex/data/futbol-data/models/football/mhr-v1.2.0/LICENSE.txt'
    if not license_file.exists():license_file=license_file.parent/'assets/LICENSE.txt'
    import html
    (out/'license.html').write_text('<!doctype html><meta charset="utf-8"><title>MHR Apache License2.0</title><pre>'+html.escape(license_file.read_text())+'</pre>')
    mime={'.html':'text/html','.js':'text/javascript','.bin':'application/octet-stream','.jpg':'image/jpeg'}
    files=[{'name':p.name,'mime':mime[p.suffix],'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(out.iterdir())]
    manifest={'schema':'futbol-mhr-fit-pilot/1','entrypoint':'index.html','files':files,'interactive':{'scripts':['three.min.js','OrbitControls.js','viewer.js'],'binaries':['body.bin']+[f['file']for f in motion_files]},'binary_format':{'magic':'MHRFIT01','endianness':'little','header':'magic8,nverts:u32,nindices:u32,sourcePTS:f64 (24bytes)','data':'XYZ:nverts*3f32 (worldzup, inherited calibration), RGB:nverts*3u8, faces:nindices*u16','motion':'MHRANM01 + frame_count:u32,nverts:u32,start_frame:u32,fps:f64; each frame presentation:f64 + XYZ:nverts*3f32; same topology, three25frame chunks'},'source':{'fit_metrics_sha256':sha(fit/'metrics.json'),'source_pts':pts,'people':1,'observed_keys':3 if motion else 1,'animated_frames':75 if motion else 1,'model':'MHRv1.2.0/LOD1, neutral-shape prior, linear skinning without pose correctives','mhr_commit':'ff84eb4e163acf08dee733da475a43c3254a9233'},'limitations':['One provisional player, three pose keys interpolated over3s; not900s of volumetric human reconstruction.','Body anatomy and hidden volume come from the model prior, not a measured scan.','Pose, feet and calibration are estimates; observed mask is a model prediction, not manual ground truth.','Joint fit and silhouette agreement are reported separately; human/independent visual acceptance pending.'],'metrics':config['metrics'],'motion':config.get('motion')}
    manifest['client_limits']={'geometry_frames':75 if motion else 1,'resident_motion_chunks':3 if motion else 0,'geometry_array_estimate_bytes':(75*n*12 if motion else 0)+n*48+ni*2,'scope':'geometry storage estimate, excluding renderer/browser/framebuffer; no enforced browser RAM quota'}
    manifest['binary_format']['units']='inherited approximate world calibration; zup/meters assumed, not verified physical dimensions'
    if motion:manifest['source']['motion_keys']=[{k:r[k]for k in ('source_pts','presentation','local_track_id')}for r in mm['keys']['keys']]
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'output':str(out),'bytes':sum(f['bytes']for f in files),'manifest_sha256':sha(out/'manifest.json')}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fit',type=Path,required=True);p.add_argument('--scene',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--motion',type=Path);a=p.parse_args();build(a.fit,a.scene,a.vendor,a.output,a.motion)
