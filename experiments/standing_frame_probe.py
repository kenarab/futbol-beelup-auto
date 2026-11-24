"""One-frame CPU model/framing probe before a full queued campaign."""
import argparse,json,resource,struct,time
from pathlib import Path
import cv2
import numpy as np
import torch
from ultralytics import YOLO
from scene3d_probe import view_rays,remap_maps


def run(contract,image_path,out):
    torch.set_num_threads(2);cv2.setNumThreads(2);c=json.loads(contract.read_text());out.mkdir(exist_ok=False)
    image=cv2.imread(str(image_path));lens=json.loads(Path(c['lens']['file']).read_text());rays,_=view_rays(1024,768,80)
    models=[YOLO(c[k]['file'])for k in ('segmentation','pose')];rows=[];tiles=[];records=[];start=time.monotonic()
    for i,((yaw,pitch),matrix)in enumerate(zip(c['views'],c['view_rotations'])):
        mx,my,_=remap_maps(lens,np.array(matrix),rays);view=cv2.remap(image,mx,my,cv2.INTER_LINEAR);counts=[]
        for kind,model in enumerate(models):
            p=model.predict(view,device='cpu',imgsz=c['imgsz'],half=False,classes=[0],conf=.12,iou=.7,max_det=30,retina_masks=True,verbose=False,save=False)[0]
            counts.append(len(p.boxes))
            if kind==0:tile=p.plot(boxes=True,labels=False,conf=False)
            boxes=p.boxes.data.cpu().numpy();poses=p.keypoints.data.cpu().numpy()if kind==1 and p.keypoints is not None else None;masks=p.masks.data.cpu().numpy()if kind==0 and p.masks is not None else None
            for j,box in enumerate(boxes):
                mask=np.zeros((128,64),np.uint8);kp=np.zeros((17,3),np.float32)
                if masks is not None:
                    x0,y0,x1,y1=np.clip(np.rint(box[:4]),[0,0,1,1],[1023,767,1024,768]).astype(int);crop=masks[j,y0:y1,x0:x1]
                    if crop.size:mask=(cv2.resize(crop,(64,128),interpolation=cv2.INTER_NEAREST)>.5).astype(np.uint8)
                if poses is not None:kp=poses[j]
                records.append(struct.pack('<2I5f',i,kind,float(box[4]),*map(float,box[:4]))+np.asarray(kp,dtype='<f4').tobytes()+np.packbits(mask,bitorder='little').tobytes())
        cv2.putText(tile,str((yaw,pitch))+str(counts),(20,35),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)
        tiles.append(cv2.resize(tile,(512,384)));rows.append({'view':[yaw,pitch],'segmentation':counts[0],'pose':counts[1]})
    if torch.cuda.is_initialized():raise RuntimeError('Unexpected CUDA in CPU probe')
    cv2.imwrite(str(out/'montage.jpg'),np.vstack([np.hstack(tiles[i:i+2])for i in range(0,6,2)]))
    head=json.dumps({'contract':c,'views':[{'R':r,'yaw':v[0],'pitch':v[1],'size':[1024,768]}for v,r in zip(c['views'],c['view_rotations'])]}).encode()
    with(out/'observations.bin').open('xb',buffering=1<<20)as f:
        f.write(b'UPRAW001'+struct.pack('<5I',1,len(c['views']),64,128,len(head))+head);f.write(struct.pack('<IddI',11244,1350.095,450.,len(records)))
        for record in records:f.write(record)
    result={'status':'cpu_one_frame_complete','presentation':450,'fixture':'decoded JPEG at450s, diagnostic rather than bit-identical source RGB','views':rows,'seconds':time.monotonic()-start,'rss_peak_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'cuda_initialized':False}
    (out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.contract,a.image,a.out)
