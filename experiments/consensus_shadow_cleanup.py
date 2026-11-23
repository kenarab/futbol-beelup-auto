"""Return to the accepted100-frame consensus replay; change only protected ground shadows."""
import argparse
import gzip
import json
from pathlib import Path
import resource
import struct
import subprocess
import time

import cv2
import numpy as np
from optical_sweep import digest
from shadow_fixtures import GROUND


FRAME_DTYPE=np.dtype([('pts','<f8'),('a','<u4'),('b','<u4'),('alpha','<f8'),
                      ('rgb','u1',(512,512,3)),('fa','<f4',(256,256,3)),('fb','<f4',(256,256,3))])
MASK_DTYPE=np.dtype([('pts','<f8'),('mask','u1',(512,512))])


def cached_frames(path):
    with path.open('rb') as stream:
        h=stream.read(88)
    if h[:8]!=b'FSRPLY01' or struct.unpack_from('<5Id',h,8)!=(100,512,256,720,540,25.):
        raise ValueError('Accepted replay changed')
    offset=88+struct.unpack_from('<I',h,84)[0]
    if path.stat().st_size!=offset+100*FRAME_DTYPE.itemsize:raise ValueError('Replay length mismatch')
    return np.memmap(path,mode='r',dtype=FRAME_DTYPE,offset=offset,shape=(100,))


def run(input_file,baseline,masks,inputs,actors,engine,out,color_only=False):
    started=time.monotonic();cv2.setNumThreads(2)
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong experiment output')
    mask_metrics=json.loads((masks/'metrics.json').read_text())
    if mask_metrics['status']!='completed' or mask_metrics['frames']!=100 or digest(masks/'person-masks.bin')!=mask_metrics['mask_sha256']:
        raise ValueError('Need completed person masks')
    with (masks/'person-masks.bin').open('rb') as f:
        if f.read(20)!=b'PMSK0001'+struct.pack('<3I',100,512,512):raise ValueError('Person-mask format')
    people=np.memmap(masks/'person-masks.bin',mode='r',dtype=MASK_DTYPE,offset=20,shape=(100,))
    frames=cached_frames(input_file)
    if not np.allclose(people['pts'],frames['pts'],rtol=0,atol=1e-6):raise ValueError('Mask/source timing mismatch')
    out.mkdir(parents=True,exist_ok=False)
    training=[]
    for t in (900,1080,1200,1380,1620,1740):
        bgr=cv2.imread(str(inputs/f'frame-{t}.png'))
        if bgr is None:raise ValueError('Missing observed background fixture')
        training.append(cv2.resize(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB),(512,512),interpolation=cv2.INTER_AREA))
    background=np.median(np.stack(training),axis=0).astype(np.uint8)
    model=cv2.createBackgroundSubtractorMOG2(history=100,varThreshold=16,detectShadows=True);model.setShadowThreshold(.35)
    for _ in range(3):
        for rgb in training:model.apply(rgb,learningRate=.12)
    for _ in range(8):model.apply(background,learningRate=.3)
    ground=np.zeros((512,512),np.uint8);cv2.fillPoly(ground,[np.rint(np.asarray(GROUND)/2).astype(np.int32)],255)
    observations={}
    with gzip.open(actors,'rt') as stream:
        next(stream)
        for line in stream:
            row=json.loads(line)
            if row['source_pts']>942.1:break
            if row['source_pts']>=937.95:observations[round(row['source_pts'],3)]=row['people']
    fallback_rows=[];protection_counts=[];block=out/'shadow-input.bin'
    with block.open('xb',buffering=8<<20) as target:
        target.write(b'FSHSEQ01'+struct.pack('<3I',512,512,100));target.write(background.tobytes());target.write(ground.tobytes());last_flush=time.monotonic()
        for index,row in enumerate(frames):
            rgb=np.asarray(row['rgb']);candidate=model.apply(rgb,learningRate=0)
            protected=cv2.dilate(np.asarray(people[index]['mask']),np.ones((3,3),np.uint8));fallback=0
            # This local regression conservatively leaves the distant upper
            # band untouched. Old detector boxes also enclosed cast shadows;
            # they are not body ground truth and cannot protect near shadows.
            protected[:125,:]=255
            # Colored-light shadows can enter MOG2's foreground label. It is
            # only a proposal: Rust still requires dimmed-ground chromatic
            # consistency, a usable consensus plane and no protected person.
            candidate=np.where(candidate>0,127,0).astype(np.uint8)
            # Bright ball/shoes/field marks stay intact; no green-pixel rejection.
            values=rgb.astype(np.int16)
            bright=(values.min(axis=2)>130)&(values.max(axis=2)>170)&(np.ptp(values,axis=2)<45)
            protected[bright]=255
            if index==0 and not (protected[149,89]>0 and protected[142,144]>0):
                raise ValueError('Near green/dark-shirt body check failed; preserve baseline')
            target.write(struct.pack('<d',row['pts']));target.write(candidate.tobytes());target.write(protected.tobytes())
            fallback_rows.append(fallback);protection_counts.append(int((protected>0).sum()))
            if time.monotonic()-last_flush>=3:target.flush();last_flush=time.monotonic()
    subprocess.run([str(engine),'--replay-shadow-color' if color_only else '--replay-shadow',str(input_file),str(block),str(out/'render')],check=True,timeout=600)
    shadow=json.loads((out/'render/shadow-metrics.json').read_text())
    if shadow['consensus_ground_plane'] is None or not any(row['removed_ground_pixels']>0 for row in shadow['rows']):
        raise ValueError('No useful shadow correction; accepted baseline unchanged')
    source=np.memmap(baseline,mode='r',dtype='u1',shape=(100,540,720,3))
    clean=np.memmap(out/'render/fixed.rgb',mode='r',dtype='u1',shape=(100,540,720,3))
    final=out/'report';final.mkdir();outputs=[]
    for name,video in (('before',source),('after',clean)):
        path=final/(name+'.mp4')
        command=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','720x540','-r','25','-i','pipe:0','-an',
                 '-vf','scale=360:270:flags=area,scale=720:540:flags=neighbor','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        encoder=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for frame in video:
                styled=cv2.stylization(np.asarray(frame),sigma_s=40,sigma_r=.25)
                encoder.stdin.write(styled.tobytes())
            encoder.stdin.close()
            if encoder.wait(timeout=120):raise RuntimeError(encoder.stderr.read().decode(errors='replace'))
        finally:
            if encoder.poll() is None:encoder.kill();encoder.wait()
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames,duration,width,height','-of','json',str(path)]))['streams'][0]
        if probe['nb_read_frames']!='100' or abs(float(probe['duration'])-4)>.001:raise ValueError('Corrective clip timing mismatch')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(path),'-f','null','-'],capture_output=True,check=True,timeout=60)
        outputs.append({'name':path.name,'bytes':path.stat().st_size,'sha256':digest(path),'probe':probe})
    accepted=np.memmap(out/'render/accepted-shadow-masks.bin',mode='r',dtype=MASK_DTYPE,offset=20,shape=(100,))
    for index in (0,25,50,75,99):
        rgb=np.asarray(frames[index]['rgb']).copy();rgb[accepted[index]['mask']>0]=[235,130,40]
        cv2.imwrite(str(final/f'mask-{index}.jpg'),cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,90])
    for name in ('before','after'):
        capture=cv2.VideoCapture(str(final/(name+'.mp4')));capture.set(cv2.CAP_PROP_POS_FRAMES,40);ok,image=capture.read();capture.release()
        if not ok:raise ValueError('Cannot read illustrated poster')
        cv2.imwrite(str(final/(name+'.jpg')),image,[cv2.IMWRITE_JPEG_QUALITY,90])
    result={'status':'completed','frames':100,'duration':4,'source_first':float(frames['pts'][0]),'source_last':float(frames['pts'][-1]),
            'baseline_input_sha256':digest(input_file),'baseline_raw_sha256':digest(baseline),'person_masks_sha256':mask_metrics['mask_sha256'],
            'shadow':shadow,'fallback_box_counts':fallback_rows,'protected_pixel_counts':protection_counts,'outputs':outputs,
            'wall_seconds':time.monotonic()-started,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'body_protection':'semantic person masks+dilation; upper125source rows conservatively untouched; old near detector rectangles rejected as shadow-contaminated',
            'geometry_policy':'all consensus ranges preserved' if color_only else 'accepted shadow ranges set on estimated ground plane',
            'process_io':Path('/proc/self/io').read_text(),'engine_sha256':digest(engine),'adapter_sha256':digest(Path(__file__)),
            'limitations':'Local pre-kickoff100frame regression, no new consensus inference; conservative mask is not validated body segmentation/lighting calibration or full900s cleanup'}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('shadow','fallback_box_counts','protected_pixel_counts','process_io')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('input','baseline','masks','inputs','actors','engine','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--color-only',action='store_true')
    a=p.parse_args();run(a.input,a.baseline,a.masks,a.inputs,a.actors,a.engine,a.output,a.color_only)
