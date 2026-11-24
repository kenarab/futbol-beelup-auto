"""Bounded CPU fitting of an anatomical rig to Rust-exported observed joints."""
import argparse
import json
import math
import os
from pathlib import Path
import resource
import signal
import struct
import sys
import threading
import time


def read_targets(path):
    data=path.read_bytes()
    if len(data)<44 or data[:8]!=b'MHRTGT01':raise ValueError('Wrong fitting targets')
    count=struct.unpack_from('<I',data,8)[0];pts=struct.unpack_from('<d',data,12)[0];camera=struct.unpack_from('<3d',data,20)
    if not 0<count<=28 or len(data)!=44+count*316:raise ValueError('Target length/count')
    rows=[]
    for i in range(count):
        p=44+i*316;ident,flags=struct.unpack_from('<2I',data,p);score,*foot=struct.unpack_from('<4f',data,p+8)
        rows.append({'id':ident,'flags':flags,'score':score,'foot':foot,'bbox':struct.unpack_from('<4f',data,p+24),
                     'joints':struct.unpack_from('<51f',data,p+40),'world_to_view':struct.unpack_from('<9d',data,p+244)})
    return pts,camera,rows


def run(args):
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if args.output.exists()or args.output.resolve()==approved.resolve()or not args.output.resolve().is_relative_to(approved.resolve()):raise ValueError('New experiment output')
    if args.device!='cpu':raise ValueError('This pilot is CPU only; CUDA requires Nexo worker')
    args.output.mkdir(parents=True);start=time.monotonic();stop=threading.Event();samples=[];metrics={'status':'started','device':'cpu','correctives':False,'limits':{'seconds':600,'rss_bytes':int(2.25*2**30)}}
    def halt(signum,frame):raise RuntimeError('CPU time/RSS guard')
    old=signal.signal(signal.SIGTERM,halt)
    def monitor():
        while not stop.wait(.5):
            rss=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE');samples.append(rss)
            if rss>metrics['limits']['rss_bytes']or time.monotonic()-start>600:os.kill(os.getpid(),signal.SIGTERM);return
    watcher=threading.Thread(target=monitor,daemon=True);watcher.start()
    try:
        import numpy as np
        import cv2
        import torch
        sys.path.insert(0,str(args.source_code));from mhr import MHR
        torch.set_num_threads(2);cv2.setNumThreads(2)
        pts,camera,targets=read_targets(args.targets)
        def quality(r):
            kp=np.asarray(r['joints']).reshape(17,3);valid=(kp[5:17,2]>.35).sum();return (not bool(r['flags']&16),valid,r['score'],r['bbox'][3]-r['bbox'][1])
        target=max(targets,key=quality);kp=np.asarray(target['joints']).reshape(17,3)
        if (kp[5:17,2]>.35).sum()<8:raise ValueError('Insufficient visible human joints')
        loaded=time.monotonic();model=MHR.from_files(folder=args.assets,device=torch.device('cpu'),lod=1,wants_pose_correctives=False).eval();model.requires_grad_(False)
        metrics['load_seconds']=time.monotonic()-loaded
        char=model.character_torch;names=char.skeleton.joint_names
        pairs=[(5,'l_uparm'),(6,'r_uparm'),(7,'l_lowarm'),(8,'r_lowarm'),(9,'l_wrist'),(10,'r_wrist'),(11,'l_upleg'),(12,'r_upleg'),(13,'l_lowleg'),(14,'r_lowleg'),(15,'l_foot'),(16,'r_foot')]
        joint_indices=[names.index(name)for _,name in pairs];feet=[names.index(n)for n in ('l_foot','r_foot','l_ball','r_ball')]
        xy=torch.tensor(kp[[i for i,_ in pairs],:2],dtype=torch.float32);weights=torch.tensor(kp[[i for i,_ in pairs],2],dtype=torch.float32).square();weights[weights<.35**2]=0
        boxheight=max(1,target['bbox'][3]-target['bbox'][1]);camera=torch.tensor(camera,dtype=torch.float32);view=torch.tensor(target['world_to_view'],dtype=torch.float32).reshape(3,3);foot=torch.tensor(target['foot'],dtype=torch.float32)
        conversion=torch.tensor([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
        mask=torch.zeros(1,204);mask[:,6:68]=1;mask[:,126:130]=1
        padding=torch.zeros(1,117);focal=512/math.tan(math.radians(40));trace=[];best=None
        limits=char.parameter_limits;li=limits.minmax_parameter_index.long();valid_limits=(li>=0)&(li<204);li=li[valid_limits];lmin=limits.minmax_min[valid_limits];lmax=limits.minmax_max[valid_limits]
        lower=torch.full((204,),-math.pi);upper=torch.full((204,),math.pi)
        for idx,lo,hi,weight in zip(limits.minmax_parameter_index.tolist(),limits.minmax_min.tolist(),limits.minmax_max.tolist(),limits.minmax_weight.tolist()):
            if 0<=idx<204 and weight>0:lower[idx]=max(float(lower[idx]),lo);upper[idx]=min(float(upper[idx]),hi)
        standing_indices=[7,9,11,13,15,17,55,56,57,58,64,65,66,67]
        if args.standing_prior:
            # Explicit standing prior, not an observation: prevent ambiguity from
            # being explained by extreme spine twists and ankle rolls.
            for idx in standing_indices:lower[idx]=max(float(lower[idx]),-.22);upper[idx]=min(float(upper[idx]),.22)
        if (lower>upper).any():raise ValueError('Inconsistent model limits')
        prior=np.load(args.initial_fit,allow_pickle=False)if args.initial_fit else None
        initial=math.atan2(float(camera[0]-foot[0]),-float(camera[1]-foot[1]));fit_start=time.monotonic()
        for flip in ((0.,)if prior is not None else(0.,math.pi)):
            raw=(torch.tensor(prior['pose']).clone()if prior is not None else torch.zeros(1,204)).requires_grad_()
            extra=(torch.tensor(prior['extra']).clone()if prior is not None else torch.tensor([initial+flip,0.,0.,0.])).requires_grad_()
            if args.fixed_scale is not None:
                with torch.no_grad():extra[3]=math.log(args.fixed_scale)
            optimizer=torch.optim.Adam([raw,extra],lr=.035)
            for step in range(args.steps):
                optimizer.zero_grad();params=raw*mask
                joint_params=char.model_parameters_to_joint_parameters(torch.cat((params,padding),dim=1));skel=char.joint_parameters_to_skeleton_state(joint_params)
                points=skel[0,:,:3]@conversion.T/100*extra[3].exp();center=points[feet,:2].mean(0);bottom=points[feet,2].min();points=points-torch.cat((center,bottom[None]))
                a=extra[0];ca,sa=a.cos(),a.sin();zero=a*0;one=zero+1
                rotation=torch.stack((torch.stack((ca,-sa,zero)),torch.stack((sa,ca,zero)),torch.stack((zero,zero,one))))
                offset=foot+torch.stack((extra[1],extra[2],zero+.05));world=points@rotation.T+offset
                q=(world[joint_indices]-camera)@view.T;pixel=q[:,:2]/q[:,2:3].clamp_min(.2)*focal+torch.tensor([512.,384.])
                errors=((pixel-xy)/boxheight).square().sum(1);data_loss=(errors*weights).sum()/weights.sum().clamp_min(.01)
                values=params[0,li];limit_loss=(torch.relu(lmin-values).square()+torch.relu(values-lmax).square()).mean()
                loss=data_loss+.0007*params.square().mean()+.015*extra[1:3].square().sum()+.01*extra[3].square()+.01*limit_loss
                if args.standing_prior:loss=loss+.02*params[0,standing_indices].square().mean()
                if prior is not None:loss=loss+.002*(params-torch.tensor(prior['pose'])).square().mean()+.01*(extra[0]-float(prior['extra'][0])).square()
                loss.backward();optimizer.step()
                with torch.no_grad():
                    raw.copy_(torch.maximum(lower,torch.minimum(raw,upper)));extra[1:3].clamp_(-.6,.6);extra[3].clamp_(math.log(.65),math.log(1.4))
                    if args.fixed_scale is not None:extra[3]=math.log(args.fixed_scale)
                if step%25==0:trace.append({'flip':flip,'step':step,'loss':float(loss.detach()),'joint_rms_fraction':float(data_loss.detach().sqrt())})
            candidate={'loss':float(loss.detach()),'pose':(raw*mask).detach().clone(),'extra':extra.detach().clone(),'error':float(data_loss.detach().sqrt())}
            if best is None or candidate['loss']<best['loss']:best=candidate
        metrics['fit_seconds']=time.monotonic()-fit_start
        with torch.no_grad():
            params=best['pose'];extra=best['extra'];vertices,skel=model(torch.zeros(1,45),params,None,apply_correctives=False)
            base=skel[0,:,:3]@conversion.T/100*extra[3].exp();center=base[feet,:2].mean(0);bottom=base[feet,2].min();a=float(extra[0]);rotation=torch.tensor([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]])
            verts=(vertices[0]@conversion.T/100*extra[3].exp()-torch.cat((center,bottom[None])))@rotation.T+foot+torch.tensor([float(extra[1]),float(extra[2]),.05])
            shift=max(0.,.01-float(verts[:,2].min()));verts[:,2]+=shift
            joints=(base-torch.cat((center,bottom[None])))@rotation.T+foot+torch.tensor([float(extra[1]),float(extra[2]),.05+shift])
        v=verts.numpy();faces=model.faces.cpu().numpy().astype(np.uint16)
        if not np.isfinite(v).all()or len(v)>65535:raise ValueError('Invalid mesh')
        # Compare the fitted surface with the same observed one-person mask.
        block=(args.targets.parent/'people-000.bin').read_bytes();nb=struct.unpack_from('<I',block,52)[0];mask=None
        for i in range(nb):
            p=56+i*1804
            if struct.unpack_from('<I',block,p)[0]==target['id']:mask=np.unpackbits(np.frombuffer(block,dtype=np.uint8,count=1024,offset=p+764),bitorder='little').reshape(128,64)*255
        if mask is None:raise ValueError('Matched observation mask missing')
        bx=np.rint(target['bbox']).astype(int);x0,y0,x1,y1=bx;observed=np.zeros((768,1024),np.uint8)
        observed[y0:y1,x0:x1]=cv2.resize(mask,(x1-x0,y1-y0),interpolation=cv2.INTER_NEAREST)
        q=(v-camera.numpy())@view.numpy().T;pixels=q[:,:2]/q[:,2:3]*focal+np.array([512.,384.]);predicted=np.zeros_like(observed)
        for face in faces:
            if (q[face,2]>.2).all():cv2.fillConvexPoly(predicted,np.rint(pixels[face]).astype(np.int32),255)
        intersection=int(((observed>0)&(predicted>0)).sum());union=int(((observed>0)|(predicted>0)).sum());iou=intersection/max(1,union)
        final_q=(joints[joint_indices]-camera)@view.T;final_xy=final_q[:,:2]/final_q[:,2:3]*focal+torch.tensor([512.,384.]);final_error=float(((((final_xy-xy)/boxheight).square().sum(1)*weights).sum()/weights.sum()).sqrt())
        # Source-derived frontal colors. Hidden/back vertices keep an explicit neutral appearance.
        scene=json.loads(args.scene.read_text());R=np.array(scene['world_to_source_camera']);C=np.array(scene['camera_world']);rays=(v-C)@R.T
        from scene3d_probe import fisheye_project
        sx,sy,_=fisheye_project(rays,scene['lens']['params']);image=cv2.cvtColor(cv2.imread(str(args.image)),cv2.COLOR_BGR2RGB)
        colors=cv2.remap(image,(sx-.5).astype(np.float32).reshape(-1,1),(sy-.5).astype(np.float32).reshape(-1,1),cv2.INTER_LINEAR).reshape(-1,3)
        normals=np.zeros_like(v);tri=np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]])
        for k in range(3):np.add.at(normals,faces[:,k],tri)
        ix=np.rint(pixels[:,0]).astype(int);iy=np.rint(pixels[:,1]).astype(int);inframe=(ix>=0)&(ix<1024)&(iy>=0)&(iy<768);inmask=np.zeros(len(v),bool);inmask[inframe]=observed[iy[inframe],ix[inframe]]>0
        visible=((normals*(C-v)).sum(1)>0)&inmask;colors[~visible]=[90,103,88];colors=(np.rint(colors.astype(float)/32)*32).clip(0,255).astype(np.uint8)
        from scene3d_probe import view_rays,remap_maps
        rays_view,_=view_rays(1024,768,80);view_to_source=R@view.numpy().T;mx,my,_=remap_maps(scene['lens'],view_to_source,rays_view)
        overlay=cv2.remap(cv2.cvtColor(image,cv2.COLOR_RGB2BGR),mx,my,cv2.INTER_LINEAR);tint=overlay.copy();tint[observed>0]=(40,180,60);tint[predicted>0]=(180,80,180);overlay=cv2.addWeighted(overlay,.6,tint,.4,0)
        for wanted,fitted,w in zip(xy.numpy(),final_xy.numpy(),weights.numpy()):
            if w>0:cv2.circle(overlay,tuple(np.rint(wanted).astype(int)),4,(30,240,30),-1);cv2.circle(overlay,tuple(np.rint(fitted).astype(int)),3,(40,40,255),-1)
        cv2.imwrite(str(args.output/'reprojection.jpg'),overlay)
        path=args.output/'body.bin'
        with path.open('xb',buffering=1<<20)as f:
            f.write(b'MHRFIT01'+struct.pack('<IId',len(v),faces.size,pts));f.write(v.astype('<f4').tobytes());f.write(colors.tobytes());f.write(faces.astype('<u2').tobytes())
        np.savez_compressed(args.output/'fit.npz',pose=params.numpy(),extra=extra.numpy(),joints=joints.numpy(),target_joints=kp,view=view.numpy(),camera=camera.numpy())
        shutil_source=args.output/'source.jpg';shutil_source.write_bytes(args.image.read_bytes())
        violations=int(((params[0]<lower-1e-5)|(params[0]>upper+1e-5)).sum())
        metrics.update(status='completed',standing_prior=args.standing_prior,standing_prior_bounds_radians=.22 if args.standing_prior else None,source_pts=pts,target_id=target['id'],foot_world=target['foot'],hard_joint_limits=True,joint_limit_violations=violations,visible_joint_count=int((weights.numpy()>0).sum()),joint_rms_fraction_before_contact=best['error'],joint_rms_fraction=final_error,model_silhouette_iou=iou,mask_is_model_prediction_not_manual_ground_truth=True,vertices=len(v),triangles=len(faces),floor_shift_m=shift,body_height_m=float(v[:,2].max()-v[:,2].min()),cuda_initialized=torch.cuda.is_initialized(),trace=trace,anatomy='MHR neutral-shape articulated prior fit to observed joints; hidden volume not measured; linear skinning without pose correctives',body_file=str(path))
        if metrics['cuda_initialized']:raise RuntimeError('Unexpected CUDA')
    except BaseException as e:metrics.update(status='failed',error=type(e).__name__+': '+str(e));raise
    finally:
        stop.set();watcher.join(timeout=2);signal.signal(signal.SIGTERM,old)
        metrics.update(wall_seconds=time.monotonic()-start,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,rss_sample_peak=max(samples,default=0),process_io=Path('/proc/self/io').read_text())
        (args.output/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps({k:v for k,v in metrics.items()if k not in ('trace','process_io')}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,required=True);p.add_argument('--source-code',type=Path,required=True);p.add_argument('--targets',type=Path,required=True);p.add_argument('--scene',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--steps',type=int,default=300);p.add_argument('--device',choices=['cpu'],required=True);p.add_argument('--initial-fit',type=Path);p.add_argument('--fixed-scale',type=float);p.add_argument('--standing-prior',action='store_true');run(p.parse_args())
