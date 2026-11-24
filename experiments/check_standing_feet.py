"""Source/raw-mask/before/after comparisons; model-mask retention is not ground truth."""
import argparse,json,struct,subprocess
from pathlib import Path
import cv2
import numpy as np
from mhr_motion_probe import read_sequence
from scene3d_probe import view_rays,remap_maps


def meshes(path):
    data=path.read_bytes();n=struct.unpack_from('<I',data,8)[0];offset=32;frames=[]
    for _ in range(n):
        _,_,_,count=struct.unpack_from('<IddI',data,offset);offset+=24;people={}
        for _ in range(count):
            ident=struct.unpack_from('<I',data,offset)[0];mask=np.unpackbits(np.frombuffer(data,dtype=np.uint8,count=1024,offset=offset+764),bitorder='little').reshape(128,64);people[ident]=mask;offset+=1804
        frames.append(people)
    if offset!=len(data):raise ValueError('Mesh length')
    return frames


def run(a):
    a.output.mkdir(parents=True,exist_ok=False);cv2.setNumThreads(2);scene=json.loads(a.scene.read_text());_,before=read_sequence(a.before/'fit-sequence.bin');_,after=read_sequence(a.after/'fit-sequence.bin');bm=meshes(a.before/'people-000.bin');am=meshes(a.after/'people-000.bin')
    probe=a.raw.read_bytes();meta_n=struct.unpack_from('<I',probe,24)[0];meta=json.loads(probe[28:28+meta_n]);at=28+meta_n;raw_frames=[]
    for _ in before:
        n=struct.unpack_from('<I',probe,at+20)[0];at+=24;rows=[]
        for _ in range(n):
            view,kind=struct.unpack_from('<2I',probe,at);box=struct.unpack_from('<4f',probe,at+12);mask=np.unpackbits(np.frombuffer(probe,dtype=np.uint8,count=1024,offset=at+232),bitorder='little').reshape(128,64);rows.append((view,kind,box,mask));at+=1256
        raw_frames.append(rows)
    command=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(a.video),'-vf',"select='eq(n,2250)+eq(n,3900)'",'-frames:v','2','-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    images=subprocess.run(command,capture_output=True,timeout=120,check=True).stdout
    if len(images)!=2*1024*1024*3:raise ValueError('Source frame count')
    findings=[]
    rays,_=view_rays(1024,768,80)
    def key(record):return tuple(struct.unpack_from('<4f',record,24))+tuple(round(v,6)for v in struct.unpack_from('<9d',record,244))
    for j,fi in enumerate((2,7)):
        image=np.frombuffer(images,dtype=np.uint8,count=1024*1024*3,offset=j*1024*1024*3).reshape(1024,1024,3);targets={key(r):r for r in after[fi][2]};tiles=[]
        for record in before[fi][2]:
            other=targets.get(key(record))
            if other is None:continue
            ident=struct.unpack_from('<I',record)[0];ident2=struct.unpack_from('<I',other)[0];box=np.array(struct.unpack_from('<4f',record,24));kp=np.array(struct.unpack_from('<51f',record,40)).reshape(17,3)
            if not(kp[15:,2]>.35).any():continue
            view=np.array(struct.unpack_from('<9d',record,244)).reshape(3,3);rotation=np.array(scene['world_to_source_camera'])@view.T;mx,my,_=remap_maps(scene['lens'],rotation,rays);corrected=cv2.remap(image,mx,my,cv2.INTER_LINEAR)
            match=next((m for vi,kind,b,m in raw_frames[fi]if kind==0 and np.allclose(box,b,atol=.001)),None)
            if match is None:continue
            bmask=bm[fi][ident];nmask=am[fi][ident2];valid=kp[15:,2]>.35;ankles=kp[15:,:2][valid];local=(ankles-box[:2])/(box[2:]-box[:2])*[64,128];yy,xx=np.mgrid[:128,:64];shoe=np.zeros((128,64),bool)
            for x,y in local:shoe|=((xx+.5-x)/10)**2+((yy+.5-y)/8)**2<=1
            row={'presentation':before[fi][1],'source_pts':before[fi][0],'id_before':ident,'id_after':ident2,'raw_predicted_shoe_pixels':int((match*shoe).sum()),'before_shoe_pixels':int((bmask*shoe).sum()),'after_shoe_pixels':int((nmask*shoe).sum()),'not_human_ground_truth':True};findings.append(row)
            x0,y0,x1,y1=np.rint(box).astype(int);crop=corrected[y0:y1,x0:x1]
            if crop.size==0:continue
            fields=[crop]+[crop*cv2.resize(m.astype(np.uint8),(x1-x0,y1-y0),interpolation=cv2.INTER_NEAREST)[:,:,None]for m in (match,bmask,nmask)]
            line=np.zeros((236,4*120,3),np.uint8)
            for k,(field,title)in enumerate(zip(fields,('Original','Modelo','Anterior','Ajuste'))):
                h,w=field.shape[:2];factor=min(112/w,204/h);sized=cv2.resize(field,(max(1,round(w*factor)),max(1,round(h*factor))),interpolation=cv2.INTER_NEAREST);ox=k*120+(120-sized.shape[1])//2;line[22:22+sized.shape[0],ox:ox+sized.shape[1]]=sized;cv2.putText(line,title,(k*120+3,16),cv2.FONT_HERSHEY_SIMPLEX,.42,(220,230,220),1)
            tiles.append(line)
        if tiles:
            while len(tiles)%2:tiles.append(np.zeros_like(tiles[0]))
            montage=np.concatenate([np.concatenate(tiles[i:i+2],axis=1)for i in range(0,len(tiles),2)],axis=0);cv2.imwrite(str(a.output/f'feet-{round(before[fi][1])}.jpg'),montage)
    (a.output/'metrics.json').write_text(json.dumps({'status':'completed','comparisons':findings,'limitation':'retention around model ankles does not validate shoe pixels or distinguish every cast shadow'},indent=2)+'\n');print(json.dumps(findings))


if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument('--'+name,type=Path,required=True)for name in ('before','after','raw','scene','video','output')];run(p.parse_args())
