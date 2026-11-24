"""OpenCV CPU flow interchange only; association and world geometry stay in Rust."""
import argparse,json,os,resource,signal,struct,subprocess,threading,time
from pathlib import Path
import cv2
import numpy as np


def records(folder):
    frames=[]
    for path in sorted(folder.glob('people-*.bin')):
        d=path.read_bytes()
        if d[:8]!=b'UPMESH01':raise ValueError('Need association output')
        count=struct.unpack_from('<I',d,8)[0];at=32
        for _ in range(count):
            index,pts,pres,n=struct.unpack_from('<IddI',d,at);at+=24;rows=[]
            for _ in range(n):
                r=d[at:at+1804];at+=1804;ident=struct.unpack_from('<I',r)[0];uv=np.array([struct.unpack_from('<2H',r,56+k*16)for k in range(45)],np.float32)/65535;uv[:,1]=1-uv[:,1];mask=np.unpackbits(np.frombuffer(r,dtype=np.uint8,count=1024,offset=764),bitorder='little').reshape(128,64);rows.append({'id':ident,'uv':uv*512,'mask':mask})
            frames.append({'index':index,'pts':pts,'presentation':pres,'people':rows})
        if at!=len(d):raise ValueError('Record length')
    anchors=(folder/'anchors.bin').read_bytes()
    if anchors[:8]!=b'UPANCH01'or struct.unpack_from('<I',anchors,8)[0]!=len(frames):raise ValueError('Anchors')
    at=12
    for frame in frames:
        n=struct.unpack_from('<I',anchors,at)[0];at+=4
        if n!=len(frame['people']):raise ValueError('Anchor count')
        for person in frame['people']:
            ident,source,record=struct.unpack_from('<3I',anchors,at);at+=12
            if ident!=person['id']or source>=len(frames):raise ValueError('Anchor timeline')
            person['anchor']=source
    if at!=len(anchors):raise ValueError('Anchor trailing')
    return frames


def sample(field,points):
    return cv2.remap(field,points[:,0].astype(np.float32).reshape(-1,1),points[:,1].astype(np.float32).reshape(-1,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT).reshape(-1,2)


def check_sampling(frames):
    if not 2<=len(frames)<=75:raise ValueError('Bounded flow pilot2..75frames')
    start=round(frames[0]['presentation']*5)/5
    if any(abs(f['presentation']-(start+i/5))>.05 for i,f in enumerate(frames)):raise ValueError('Nonconsecutive image/geometry samples')
    return start


def propagate(points,source,target,forward,backward,foreground):
    points=points.copy();valid=np.ones(len(points),bool)
    direction=1 if target>=source else -1
    for i in range(source,target,direction):
        a,b=(forward[i],backward[i])if direction>0 else(backward[i-1],forward[i-1]);delta=sample(a,points);end=points+delta;error=np.linalg.norm(delta+sample(b,end),axis=1);good=(error<.8)&(end[:,0]>=1)&(end[:,0]<511)&(end[:,1]>=1)&(end[:,1]<511)
        if (good&foreground).sum()>=3:
            # Background corners of the control net follow the same person,
            # rather than dragging the torso toward stationary pitch texture.
            delta[~foreground]=np.median(delta[good&foreground],axis=0)
        points+=delta;valid&=good
    fraction=float(valid[foreground].mean())if foreground.any()else 0.
    return points,fraction


def run(a):
    root=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if a.output.exists()or not a.output.resolve().is_relative_to(root.resolve()):raise ValueError('New experiment output')
    a.output.mkdir(parents=True);start=time.monotonic();stop=threading.Event();cv2.setNumThreads(2)
    def interrupt(signum,frame):raise RuntimeError('CPU flow guard')
    old=signal.signal(signal.SIGTERM,interrupt)
    def watch():
        while not stop.wait(.5):
            try:rss=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
            except Exception:os.kill(os.getpid(),signal.SIGTERM);return
            if rss>int(2.25*2**30)or time.monotonic()-start>600:os.kill(os.getpid(),signal.SIGTERM);return
    thread=threading.Thread(target=watch,daemon=True);thread.start();metrics={'status':'started','device':'cpu'}
    try:
        frames=records(a.input)
        begin=check_sampling(frames);cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(begin),'-i',str(a.video),'-frames:v',str(len(frames)),'-vf','scale=512:512','-pix_fmt','gray','-f','rawvideo','pipe:1'];raw=subprocess.run(cmd,capture_output=True,check=True,timeout=120).stdout
        if len(raw)!=len(frames)*512*512:raise ValueError('Keyframe decode count')
        images=np.frombuffer(raw,np.uint8).reshape(len(frames),512,512);forward=[];backward=[]
        for one,two in zip(images,images[1:]):
            forward.append(cv2.calcOpticalFlowFarneback(one,two,None,.5,4,21,4,7,1.5,0));backward.append(cv2.calcOpticalFlowFarneback(two,one,None,.5,4,21,4,7,1.5,0))
        fractions=[];rows=[]
        with (a.output/'flow.bin').open('xb',buffering=4<<20)as f:
            f.write(b'UVFLOW01'+struct.pack('<I',len(frames)))
            for i,frame in enumerate(frames):
                f.write(struct.pack('<I',len(frame['people'])))
                for person in frame['people']:
                    yy,xx=np.mgrid[0:9,0:5];foreground=person['mask'][np.minimum(127,yy*16),np.minimum(63,xx*16)].reshape(-1)>0
                    current,one=propagate(person['uv'],person['anchor'],i,forward,backward,foreground);end,two=propagate(current,i,min(i+1,len(frames)-1),forward,backward,foreground);confidence=min(one,two);fractions.append(confidence)
                    f.write(struct.pack('<If',person['id'],confidence));f.write(np.concatenate((current,end)).astype('<f4').__mul__(2).tobytes());rows.append({'frame':i,'id':person['id'],'anchor':person['anchor'],'valid_fraction':confidence})
        metrics.update(status='completed',frames=len(frames),flow_scale=512,forward_backward_threshold_pixels=.8,valid_fraction_mean=float(np.mean(fractions)),rows=rows,wall_seconds=time.monotonic()-start,opencv_version=cv2.__version__)
    except BaseException as e:metrics.update(status='failed',error=type(e).__name__+':'+str(e));raise
    finally:
        stop.set();thread.join(timeout=2);signal.signal(signal.SIGTERM,old);metrics.update(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,process_io=Path('/proc/self/io').read_text());(a.output/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps({k:v for k,v in metrics.items()if k not in ('rows','process_io')}))


if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument('--'+name,type=Path,required=True)for name in ('input','video','output')];run(p.parse_args())
