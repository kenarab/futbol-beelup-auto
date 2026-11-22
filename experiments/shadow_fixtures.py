"""OpenCV/codec adapter for eight fixed-camera shadow fixtures; CPU only.

No detector or light calibration claim. Analyst boxes are provisional protection,
not ground truth. Rust owns the compositing gates; originals remain unchanged.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import resource
import struct
import subprocess
import time

import cv2
import numpy as np

PROTECTED={
    1500: [(155,217,190,277),(313,248,370,351),(500,166,540,216),
           (548,249,604,339),(657,220,695,282),(745,347,806,419),
           (811,327,850,382),(795,403,856,471),(427,369,492,490),
           (491,428,561,542),(359,315,385,338)],
    1770: [(286,310,338,411),(221,338,279,449),(169,292,220,379),
           (81,288,110,336),(101,267,134,322),(133,222,158,275),
           (180,210,215,268),(226,216,267,287),(257,188,288,246),
           (390,153,430,214),(323,650,348,674)]}
GROUND=((210,230),(600,200),(840,355),(900,655),(700,680),(300,585),(90,420))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def run(inputs,engine,out):
    started=time.monotonic()
    approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if not out.resolve().is_relative_to(approved.resolve()) or out.resolve()==approved.resolve():raise ValueError('Output outside experiment disk')
    out.mkdir(parents=True,exist_ok=False)
    files=sorted(inputs.glob('frame-*.png'))
    if len(files)!=8:raise ValueError('Expected the eight prepared source fixtures')
    frames={int(p.stem.split('-')[1]):cv2.cvtColor(cv2.imread(str(p)),cv2.COLOR_BGR2RGB) for p in files}
    if any(v.shape!=(1024,1024,3) for v in frames.values()):raise ValueError('Wrong source shape')
    heldout=set(PROTECTED);training=[v for k,v in frames.items() if k not in heldout]
    median=np.median(np.stack(training),axis=0).astype(np.uint8)
    model=cv2.createBackgroundSubtractorMOG2(history=100,varThreshold=16,detectShadows=True)
    model.setShadowThreshold(.35)
    for _ in range(3):
        for frame in training:model.apply(frame,learningRate=.12)
    # Keep the median as the latest dominant ground reference, never learn eval.
    for _ in range(8):model.apply(median,learningRate=.3)
    ground=np.zeros((1024,1024),np.uint8)
    cv2.fillPoly(ground,[np.array(GROUND,np.int32)],255)
    rows=json.loads((inputs/'source-frames.json').read_text())
    # Source mapping structure is validated without guessing timestamps.
    rows=rows['frames'] if isinstance(rows,dict) else rows
    by_request={int(row['requested_seconds']):row for row in rows}
    for t in frames:
        if sha(inputs/f'frame-{t}.png')!=by_request[t]['sha256']:raise ValueError('Source fixture hash changed')
    block=out/'fixtures.bin';metadata=[];protections={}
    with block.open('xb',buffering=8<<20) as stream:
        stream.write(b'FSHAD001'+struct.pack('<3I',1024,1024,len(heldout)))
        stream.write(median.tobytes());stream.write(ground.tobytes())
        for t in sorted(heldout):
            frame=frames[t];candidate=model.apply(frame,learningRate=0)
            protected=np.zeros((1024,1024),np.uint8)
            for x0,y0,x1,y1 in PROTECTED[t]:protected[max(0,y0-2):min(1024,y1+2),max(0,x0-2):min(1024,x1+2)]=255
            protections[t]=protected
            pts=float(by_request[t]['decoded_pts'])
            stream.write(struct.pack('<d',pts));stream.write(frame.tobytes());stream.write(candidate.tobytes());stream.write(protected.tobytes())
            metadata.append({'requested_seconds':t,'decoded_pts':pts,'source_sha256':sha(inputs/f'frame-{t}.png'),
                             'protected_boxes':PROTECTED[t],'mog2_shadow_pixels':int((candidate==127).sum())})
    subprocess.run([str(engine),'--shadow-fixtures',str(block),str(out/'engine')],check=True,timeout=300,capture_output=True)
    metrics=json.loads((out/'engine/metrics.json').read_text());artifacts=[]
    def save(name,image):
        p=out/name
        ok,encoded=cv2.imencode(p.suffix,cv2.cvtColor(image,cv2.COLOR_RGB2BGR))
        if not ok:raise RuntimeError('Image encoding failed')
        with p.open('xb',buffering=8<<20) as stream:stream.write(encoded.tobytes())
        artifacts.append({'name':name,'bytes':p.stat().st_size,'sha256':sha(p)})
    with (out/'engine/cleaned.bin').open('rb') as stream:
        if stream.read(8)!=b'FSHCLEAN' or struct.unpack('<3I',stream.read(12))!=(1024,1024,2):raise ValueError('Bad engine output')
        for item in metadata:
            t=item['requested_seconds'];pts=struct.unpack('<d',stream.read(8))[0]
            if pts!=item['decoded_pts']:raise ValueError('PTS changed')
            clean=np.frombuffer(stream.read(1024*1024*3),np.uint8).reshape(1024,1024,3)
            mask=np.frombuffer(stream.read(1024*1024),np.uint8).reshape(1024,1024)
            protected=protections[t]>0
            changed=np.any(clean!=frames[t],axis=2)
            item['protected_changed_pixels']=int((changed&protected).sum())
            if item['protected_changed_pixels']:raise RuntimeError('Protected body/ball pixels altered')
            overlay=frames[t].copy();overlay[mask>0]=[210,120,30]
            save(f'{t}-original.jpg',frames[t]);save(f'{t}-clean.jpg',clean);save(f'{t}-mask.jpg',overlay)
            # Lossless audit masks/cleaned RGB, separate from JPEG viewing exports.
            save(f'{t}-clean.png',clean);save(f'{t}-mask.png',np.repeat(mask[...,None],3,axis=2))
        if stream.read(1):raise ValueError('Trailing engine output')
    metrics.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                   opencv_version=cv2.__version__,source_frames=metadata,training_requested=sorted(set(frames)-heldout),
                   engine_sha256=sha(engine),artifacts=artifacts,light_origins_confirmed=False,
                   code_sha256={p.name:sha(p) for p in (Path(__file__),Path(__file__).with_name('ray_shadows.rs'),Path(__file__).with_name('ray_sweep_engine.rs'))},
                   source_manifest_sha256=sha(inputs/'source-frames.json'),background_rgb_sha256=hashlib.sha256(median.tobytes()).hexdigest(),
                   model_settings={'name':'OpenCV MOG2','history':100,'varThreshold':16,'detectShadows':True,'shadowThreshold':.35,
                                   'training_passes':3,'training_rate':.12,'median_passes':8,'median_rate':.3,'evaluation_rate':0},
                   protection_scope='Provisional analyst boxes, not owner labels; changes outside boxes require visual review',
                   process_io=Path('/proc/self/io').read_text())
    (out/'summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
    sections=''.join(f'<section><h2>Cuadro {m["decoded_pts"]:g} s</h2><div>'+''.join(
        f'<figure><img src="{m["requested_seconds"]}-{kind}.jpg"><figcaption>{label}</figcaption></figure>'
        for kind,label in [('original','Original'),('clean','Limpieza candidata'),('mask','Naranja: píxeles reemplazados')])+'</div></section>' for m in metadata)
    page='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Sombras · prueba acotada</title>
<style>body{font:16px system-ui;background:#101612;color:#e8ede6;max-width:1600px;margin:2rem auto;padding:1rem}h1{font-size:1.6rem}h2{font-size:1.1rem}p{max-width:80ch;line-height:1.5}div{display:flex;gap:1rem;flex-wrap:wrap}figure{margin:0;flex:1;min-width:260px}img{width:100%}figcaption{color:#b4c4b5}section{margin:2rem 0}</style>
<h1>Sombras: comparación preliminar</h1><p>Dos cuadros de evaluación, separados de los seis usados para ajustar el fondo. El naranja muestra dónde se reemplazó una sombra candidata por el fondo estimado. Las cajas que protegen cuerpos y pelota fueron marcadas por el agente y todavía requieren revisión visual.</p>
<p>Modelo de fondo MOG2 en CPU. No confirma el origen físico de los focos ni resuelve sombras dentro de las cajas. No se aplicó a los 15 minutos ni se usó para alterar el piloto 3D en GPU.</p>'''+sections+'</html>'
    (out/'index.html').write_text(page)
    print(json.dumps({'output':str(out),'wall_seconds':metrics['wall_seconds'],'peak_rss_bytes':metrics['peak_rss_bytes'],'frames':metrics['frames']}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--engine',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();cv2.setNumThreads(2);run(args.inputs,args.engine,args.output)
