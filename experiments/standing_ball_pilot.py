"""Seeded local image-ball tracking; static detector candidates are not truth."""
import argparse,json,resource,struct,subprocess,time
from pathlib import Path
import cv2
import numpy as np
from standing_flow_adapter import records


def candidates(image,background,predicted):
    x,y=predicted;left=max(0,int(x)-22);top=max(0,int(y)-22);right=min(1024,int(x)+23);bottom=min(1024,int(y)+23)
    if right-left<5 or bottom-top<5:return[]
    crop=image[top:bottom,left:right];bg=background[top:bottom,left:right];binary=((crop>140)&(crop.astype(float)-bg>12)).astype(np.uint8)
    _,_,stats,centers=cv2.connectedComponentsWithStats(binary);result=[]
    for s,c in zip(stats[1:],centers[1:]):
        a,b,w,h,area=s
        if area<4 or area>160 or max(w,h)>22 or min(w,h)<2 or a==0 or b==0 or a+w>=crop.shape[1]or b+h>=crop.shape[0]:continue
        point=np.array([c[0]+left,c[1]+top]);distance=float(np.linalg.norm(point-predicted))
        if distance<17:result.append((distance+.8*abs(np.log(area/22)),point,int(area)))
    return sorted(result,key=lambda p:p[0])


def source_checked_subset(source,out):
    """Fixed fixture acceptance from independent visual review, not tracker confidence."""
    data=bytearray(source.read_bytes())
    if data[:8]!=b'BALLUV01'or struct.unpack_from('<I',data,8)[0]!=60 or len(data)!=12+60*32:raise ValueError('Ball fixture shape')
    for i in range(60):
        if not 30<=i<=37:struct.pack_into('<I',data,12+i*32+28,0)
    with out.open('xb',buffering=1<<20)as f:f.write(data)


def run(a):
    start=time.monotonic();cv2.setNumThreads(2);frames=records(a.observations)
    if len(frames)!=60 or abs(frames[0]['presentation']-444)>.05 or abs(frames[30]['presentation']-450)>.05:raise ValueError('This seeded pilot requires the444..456s60frame fixture')
    root=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if a.output.exists()or not a.output.resolve().is_relative_to(root.resolve()):raise ValueError('New experiment output')
    a.output.mkdir(parents=True,exist_ok=False);command=['ffmpeg','-nostdin','-v','error','-threads','2','-ss','444','-i',str(a.video),'-frames:v','60','-pix_fmt','gray','-f','rawvideo','pipe:1'];raw=subprocess.run(command,capture_output=True,check=True,timeout=120).stdout
    if len(raw)!=60*1024*1024:raise ValueError('Ball source frame count')
    images=np.frombuffer(raw,np.uint8).reshape(60,1024,1024);background=np.median(images[::5],axis=0);points=[None]*60;points[30]=np.array([289.8,195.8]);points[31]=np.array([310.8,190.7]);velocity=(points[31]-points[30])/.2
    for direction,first in ((1,31),(-1,30)):
        point=points[first].copy();v=velocity.copy();missing=0
        for i in range(first+direction,60 if direction>0 else -1,direction):
            predicted=point+v*(.2*direction);found=candidates(images[i],background,predicted)
            if not found:point=predicted;missing+=1
            elif len(found)>1 and found[1][0]-found[0][0]<1.5:point=predicted;missing+=1
            else:
                new=found[0][1];v=.7*v+.3*(new-point)/(.2*direction);point=new;points[i]=point.copy();missing=0
            if missing>=2:break
    held={32:(333.3,187.3),33:(351.2,184.8),34:(370.9,183.3),35:(391.8,183.4),36:(411.8,184.2),37:(435.8,192.8)};errors={str(i):float(np.linalg.norm(points[i]-xy))if points[i]is not None else None for i,xy in held.items()};rows=[]
    with (a.output/'ball-uv.bin').open('xb',buffering=1<<20)as f:
        f.write(b'BALLUV01'+struct.pack('<I',len(frames)))
        for i,(frame,point)in enumerate(zip(frames,points)):
            tag=1 if i in(30,31)else 2 if point is not None else 0;x,y=point if point is not None else(0.,0.);f.write(struct.pack('<IddffI',frame['index'],frame['pts'],frame['presentation'],x,y,tag));rows.append({'frame':i,'presentation':frame['presentation'],'source_pts':frame['pts'],'source_uv':point.tolist()if point is not None else None,'method':'manual_seed'if i in(30,31)else'local_image_candidate'if point is not None else'unknown'})
    tiles=[]
    for i in range(0,60,3):
        rgb=cv2.cvtColor(images[i],cv2.COLOR_GRAY2BGR)
        if points[i]is not None:cv2.circle(rgb,tuple(np.rint(points[i]).astype(int)),12,(20,210,240),2)
        tile=cv2.resize(rgb[:650],(512,325));cv2.putText(tile,str(round(frames[i]['presentation'],2)),(8,22),cv2.FONT_HERSHEY_SIMPLEX,.6,(30,240,240),2);tiles.append(tile)
    cv2.imwrite(str(a.output/'ball-check.jpg'),np.concatenate([np.concatenate(tiles[i:i+4],axis=1)for i in range(0,len(tiles),4)],axis=0))
    source_checked_subset(a.output/'ball-uv.bin',a.output/'ball-verified-uv.bin')
    metrics={'status':'completed','device':'cpu','method':'two manually source-checked seed centers, local white moving-component/velocity search; no general automatic detector validation','manual_seed_frames':[30,31],'held_out_center_errors_pixels':errors,'candidate_frames':sum(p is not None for p in points),'source_checked_public_frames':list(range(30,38)),'rejected_drift_frames':[48,50],'frames':60,'rows':rows,'wall_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'process_io':Path('/proc/self/io').read_text()};(a.output/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps({k:v for k,v in metrics.items()if k not in('rows','process_io')}))


if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument('--'+name,type=Path,required=True)for name in('observations','video','output')];run(p.parse_args())
