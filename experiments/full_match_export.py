"""Complete900s codec adapter. Stream every native frame; no sparse-alpha erasure."""
from __future__ import annotations
import argparse
import gzip
import faulthandler
from fractions import Fraction
import json
from pathlib import Path
import queue
import re
import resource
import shutil
import signal
import struct
import subprocess
import threading
import time

import cv2
import numpy as np
from optical_sweep import digest

def native_pts(video):
    command=['ffprobe','-v','error','-read_intervals','895%1805','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',str(video)]
    text=subprocess.check_output(command,text=True,timeout=60)
    pts=sorted(float(row.split(',')[0]) for row in text.splitlines() if row.split(',')[0] not in ('','N/A'))
    pts=[t for t in pts if 900<=t<1800]
    if not 20000<len(pts)<25000 or len(set(pts))!=len(pts):raise ValueError('Invalid full-window source inventory')
    return pts,command

def pack_config(path,det_file,nf,inputs,fit,background):
    with det_file.open() as f:rows=[json.loads(line) for line in f if line.strip()]
    header=rows[0];rows=rows[1:]
    if len(rows)!=1800 or [r['index'] for r in rows]!=list(range(1800)):raise ValueError('Need completed full detector coverage')
    lens=json.loads((inputs/'lens.json').read_text());p=lens['params'];fit_data=json.loads(fit.read_text());q=fit_data['variants'][fit_data['selected']]['params']
    pose=cv2.Rodrigues(np.array([q[k] for k in ('rx','ry','rz')]))[0]
    rgb=cv2.cvtColor(cv2.imread(str(background)),cv2.COLOR_BGR2RGB)
    with path.open('xb',buffering=8<<20) as f:
        f.write(b'FMATCH01'+struct.pack('<4I',nf,960,540,1800))
        f.write(struct.pack('<6d',*(p[k] for k in ('cx','cy','f','k1','k2')),lens['circle_radius']))
        f.write(struct.pack('<3d',*(q[k] for k in ('Cx','Cy','Cz'))));f.write(np.asarray(pose.T,dtype='<f8').tobytes())
        f.write(np.asarray(lens['view_basis_columns'],dtype='<f8').T.tobytes());f.write(struct.pack('<5d',*(q[k] for k in ('L','W','g','goal_w','goal_h'))))
        for view in header['views']:f.write(np.asarray(view['R'],dtype='<f8').T.tobytes())
        f.write(rgb.tobytes())
        for row in rows:
            f.write(struct.pack('<dI',row['pts'],len(row['detections'])))
            for det in row['detections']:f.write(struct.pack('<2I5d',det['view'],det['class'],det['confidence'],*det['xyxy']))
    return {'lens':lens,'camera_world':[q[k] for k in ('Cx','Cy','Cz')],'world_to_source_camera':pose.tolist(),
            'goals':{k:q[k] for k in ('L','W','g','goal_w','goal_h')},'detector_metadata':header}

def stop(p):
    if p is None or p.poll() is not None:return
    p.terminate()
    try:p.wait(timeout=3)
    except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)

def run(video,detections,inputs,fit,background,engine,out,test_frames=0):
    started=time.monotonic();approved=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if out.resolve()==approved.resolve() or not out.resolve().is_relative_to(approved.resolve()):raise ValueError('Wrong output root')
    dm=json.loads((detections/'metrics.json').read_text())
    if dm['status']!='completed' or dm['frames']!=1800 or dm['views']!=5400:raise ValueError('Full CUDA detector not complete')
    pts,inventory_command=native_pts(video);full_count=len(pts)
    if test_frames:pts=pts[:test_frames]
    nf=len(pts);duration=900. if not test_frames else pts[-1]-pts[0]+.04
    out.mkdir(parents=True,exist_ok=False);package=out/'package';package.mkdir()
    config=out/'render-config.bin';scene=pack_config(config,detections/'detections.jsonl',nf,inputs,fit,background)
    shutil.copyfile(background,package/'background.jpg')
    scene.update(source_window=[900,1800],source_video_sha256=scene['detector_metadata']['contract']['video']['sha256'],
                 representation='RGB-visible upright3D surfaces; uncertain/untracked people remain visible in source-photo layer',
                 photo_texture='appearance.mp4',motion='actors.jsonl.gz',presentation='All selected native frames retained, globally normalized to900s CFR; original PTS recorded per frame',
                 projection='Pannini d1,160degrees',identities='Generic short-term track IDs; no personal identification',
                 full_source_frame_count=full_count,encoded_frames=nf)
    processes=[];threads=[];logs={};timestamps=queue.Queue();metrics={'status':'started','frames':0,'full_window':not bool(test_frames)}
    def launch(name,args,**kwargs):
        p=subprocess.Popen(args,stderr=subprocess.PIPE,**kwargs);processes.append(p);logs[name]=[]
        def read_log():
            for raw in p.stderr:
                line=raw.decode(errors='replace');logs[name].append(line)
                if name=='decode':
                    m=re.search(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:',line)
                    if m:timestamps.put(int(m[1])/90000.)
            if name=='decode':timestamps.put(None)
        thread=threading.Thread(target=read_log,daemon=True);thread.start();threads.append(thread);return p
    def encoder(name,width,height,bitrate):
        target=package/(name+'.part.mp4')
        rate=Fraction(nf)/Fraction(str(duration))
        return launch(name,['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
                           '-r',f'{rate.numerator}/{rate.denominator}','-i','pipe:0','-an','-fps_mode','passthrough','-c:v','libx264','-threads','2',
                           '-preset','fast','-b:v',f'{bitrate}k','-maxrate',f'{bitrate+600}k','-bufsize',f'{bitrate*2}k',
                           '-pix_fmt','yuv420p','-video_track_timescale','90000','-flush_packets','0','-movflags','+faststart',str(target)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL)
    try:
        decode=launch('decode',['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-threads','2','-ss','900','-copyts','-i',str(video),
                               '-frames:v',str(nf),'-an','-sn','-dn','-vf',"select='gte(t,900)*lt(t,1800)',showinfo",'-pix_fmt','rgb24',
                               '-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE)
        render=launch('render',[str(engine),'--match-stream',str(config),str(out/'engine')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        appearance=encoder('appearance',1024,1024,1300);preview=encoder('view',960,540,2400)
        last_flush=time.monotonic()
        with (out/'timeline.jsonl').open('x',buffering=1<<20) as trace:
            for index,expected in enumerate(pts):
                raw=decode.stdout.read(1024*1024*3)
                if len(raw)!=1024*1024*3:raise RuntimeError(f'Incomplete source frame{index}')
                source_pts=timestamps.get(timeout=20)
                if source_pts is None or abs(source_pts-expected)>0.0001:raise RuntimeError(f'Native PTS mismatch at{index}:{source_pts}/{expected}')
                appearance.stdin.write(raw);render.stdin.write(struct.pack('<d',source_pts)+raw)
                image=render.stdout.read(960*540*3)
                if len(image)!=960*540*3:raise RuntimeError(f'Render ended at{index};'+''.join(logs['render'][-5:]))
                preview.stdin.write(image);metrics['frames']=index+1
                trace.write(json.dumps({'index':index,'source_pts':source_pts,'presentation_seconds':index*duration/nf})+'\n')
                if time.monotonic()-last_flush>3:
                    trace.flush();(out/'progress.json').write_text(json.dumps({'frames':index+1,'of':nf,'source_pts':source_pts,'elapsed_seconds':time.monotonic()-started})+'\n');last_flush=time.monotonic()
                if sum(p.stat().st_size for p in package.iterdir() if p.is_file())>920000000:raise RuntimeError('Hard final-package safety budget reached')
        for p in (render,appearance,preview):p.stdin.close()
        for p in processes:
            if p.wait(timeout=60)!=0:raise RuntimeError('Pipeline process failed;'+''.join(sum(logs.values(),[])[-5:]))
        for thread in threads:thread.join(timeout=5)
        for name in ('appearance','view'):(package/(name+'.part.mp4')).rename(package/(name+'.mp4'))
        if not test_frames:
            audio=out/'audio.m4a'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-ss','900','-i',str(video),'-t','900','-vn','-c:a','copy',str(audio)],check=True,capture_output=True,timeout=120)
            final=package/'match-2015-2030.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(package/'view.mp4'),'-i',str(audio),'-map','0:v:0','-map','1:a:0',
                            '-c','copy','-t','900','-movflags','+faststart',str(final)],check=True,capture_output=True,timeout=180)
            (package/'view.mp4').unlink()
        else:(package/'view.mp4').rename(package/'internal-check.mp4')
        with (out/'engine/actors.jsonl').open('rb') as source,(package/'actors.jsonl.gz').open('xb',buffering=8<<20) as target:
            with gzip.GzipFile(filename='',fileobj=target,mode='wb',mtime=0) as compressed:shutil.copyfileobj(source,compressed,length=1<<20)
        with (out/'timeline.jsonl').open('rb') as source,(package/'timeline.jsonl.gz').open('xb',buffering=1<<20) as target:
            with gzip.GzipFile(filename='',fileobj=target,mode='wb',mtime=0) as compressed:shutil.copyfileobj(source,compressed,length=1<<20)
        (package/'scene.json').write_text(json.dumps(scene,indent=2)+'\n')
        total=sum(p.stat().st_size for p in package.iterdir())
        if total>1000000000:raise RuntimeError('Final package exceeds owner1GB')
        movie=package/('internal-check.mp4' if test_frames else 'match-2015-2030.mp4')
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=duration,nb_read_frames,width,height','-of','json',str(movie)],timeout=180))['streams'][0]
        if int(probe['nb_read_frames'])!=nf or abs(float(probe['duration'])-duration)>.05:raise RuntimeError('Final frame count/duration mismatch')
        metrics.update(status='completed',duration=duration,source_first_pts=pts[0],source_last_pts=pts[-1],package_bytes=total,
                       movie=str(movie),probe=probe,engine=json.loads((out/'engine/metrics.json').read_text()),
                       files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in package.iterdir()])
    except BaseException as error:metrics.update(status='failed',error=type(error).__name__+': '+str(error));raise
    finally:
        for p in processes:
            try:stop(p)
            except BaseException:pass
        for thread in threads:thread.join(timeout=2)
        logroot=Path.home()/'home.codex/tmp/football-full-20261123';logroot.mkdir(parents=True,exist_ok=True)
        for name,lines in logs.items():(logroot/(out.name+'-'+name+'.log')).write_text(''.join(lines))
        metrics.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,process_io=Path('/proc/self/io').read_text())
        (out/'export-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(metrics))

if __name__=='__main__':
    faulthandler.register(signal.SIGUSR1, all_threads=True)
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('video','detections','inputs','fit','background','engine','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--test-frames',type=int,default=0);a=p.parse_args();cv2.setNumThreads(2)
    run(a.video,a.detections,a.inputs,a.fit,a.background,a.engine,a.output,a.test_frames)
