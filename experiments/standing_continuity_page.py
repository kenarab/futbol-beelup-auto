"""Package a12s paired comparison; no900s acceptance inferred from this pilot."""
import argparse,hashlib,json,shutil,struct,subprocess,time
from pathlib import Path
from scene3d_page import VENDOR,vendor_script


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def build(a):
    start=time.monotonic();root=Path.home()/'home.codex/experimentos/futbol-beelup-auto'
    if a.output.exists()or not a.output.resolve().is_relative_to(root.resolve()):raise ValueError('New experiment output')
    if shutil.disk_usage(root).free<10*2**30:raise ValueError('Experiment disk reserve')
    a.output.mkdir(parents=True);scene=json.loads(a.scene.read_text());public=a.baseline
    for name in('background.bin','background.jpg'):shutil.copyfile(public/name,a.output/name)
    shutil.copyfile(a.experiment/'pilot-deformed-reviewed/people-000.bin',a.output/'people-000.bin');shutil.copyfile(a.experiment/'ball-pilot-01/ball-verified.bin',a.output/'ball.bin')
    for name in('feet-450.jpg','feet-780.jpg'):shutil.copyfile(a.experiment/'feet-comparison-01'/name,a.output/name)
    selected=[]
    for chunk in(14,15):
        data=(public/f'people-{chunk:03}.bin').read_bytes();count,offset=struct.unpack_from('<2I',data,8);at=32
        for j in range(count):
            n=struct.unpack_from('<I',data,at+20)[0];size=24+n*1804
            if 2220<=offset+j<2280:selected.append(data[at:at+size])
            at+=size
        if at!=len(data):raise ValueError('Baseline chunk length')
    if len(selected)!=60:raise ValueError('Paired baseline length')
    (a.output/'before.bin').write_bytes(b'UPMESH01'+struct.pack('<6I',60,0,64,128,5,9)+b''.join(selected))
    command=['ffmpeg','-nostdin','-v','error','-threads','2','-ss','444','-i',str(a.video),'-frames:v','60','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','19','-movflags','+faststart',str(a.output/'appearance-keyframes.mp4')];subprocess.run(command,check=True,timeout=120)
    proof=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,duration,r_frame_rate','-of','json',str(a.output/'appearance-keyframes.mp4')],text=True))['streams'][0]
    if int(proof['nb_frames'])!=60 or abs(float(proof['duration'])-12)>.001:raise ValueError('RGB/geometry time pairing')
    for name in VENDOR:vendor_script(a.vendor,name);shutil.copyfile(a.vendor/name,a.output/name)
    config={'camera':scene['camera_world'],'goals':scene['goals'],'samples':60,'duration':12,'fps_geometry':5,'initial_time':6,'people_range':[0,28],'source_window':[1344,1356],'frames_per_chunk':60,'presentation_offset':444,'reference_offset':444,'retime_to_samples':True,'hasBall':True,'showPropagated':True}
    template=Path(__file__).with_name('standing_continuity_viewer.html').read_text();js=Path(__file__).with_name('standing_viewer.js').read_text()
    for name,filename,has_ball in(('viewer.js','people-000.bin',True),('viewer-base.js','before.bin',False)):
        config['hasBall']=has_ball;p=a.output/filename;config['chunks']=[{'file':filename,'bytes':p.stat().st_size,'sha256':sha(p),'frames':60}];(a.output/name).write_text('const CONFIG='+json.dumps(config)+';\n'+js)
    (a.output/'index.html').write_text(template)
    baseline=template.replace('<h1>Continuidad, pies y pelota · prueba de doce segundos</h1>','<h1>Versión anterior · los mismos doce segundos</h1>').replace('Corrección parcial, todavía en revisión.','Panel anterior, sin el ajuste temporal ni marcador de pelota.').replace('src="viewer.js"','src="viewer-base.js"');(a.output/'baseline.html').write_text(baseline)
    mime={'.html':'text/html','.js':'text/javascript','.bin':'application/octet-stream','.jpg':'image/jpeg','.mp4':'video/mp4'};files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'mime':mime[p.suffix]}for p in sorted(a.output.iterdir())]
    if any(f['bytes']>8<<20 for f in files):raise ValueError('Portal per-file limit')
    manifest={'schema':'futbol-continuity-pilot/1','entrypoint':'index.html','files':files,'interactive':{'scripts':['three.min.js','OrbitControls.js','viewer.js','viewer-base.js'],'binaries':['background.bin','people-000.bin','before.bin','ball.bin']},'source':{'source_window':[1344,1356],'nominal_clock':['20:22:24','20:22:36'],'source_samples':[2220,2279],'original_observations_sha256':'c701265f12b97493c632927c558ae9f5888582b36ca05d6e7659dffda912fa43','derived_rgb_frames':60,'rgb_rate':5,'reference_movie':'../futbol-standing-reviewed-20261123/appearance.mp4','reference_offset':444},'formats':{'UPMESH02':'UPMESH01header/body+45worldXYZf32nextpositions after each1804Bbody;2344Bstride,littleendian','BALLRAY1':'magic8,nframesu32,each44B:sourceIndexu32,sourcePTS/presentation2f64,worldXYZ/sourceUV5f32,methodu32;zero=unknown; ground-plane marker, not estimated ball height'},'limits':{'maximum_people':28,'resident_chunks':2,'cpu_no_cuda':True,'final_bytes':sum(r['bytes']for r in files)},'limitations':['12spilot only, not the900sdelivery.','Bodies and feet remain partially missing; count/identity unvalidated.','Flow and smoothing do not reconstruct hidden body volume or native25Hzpose.','Ball initialized by2source-checked seeds; only local tracking/partial coverage, unknown intervals retained; height not estimated.'],'processing':{'association':json.loads((a.experiment/'pilot-associated-final/metrics.json').read_text()),'deformation':json.loads((a.experiment/'pilot-deformed-reviewed/metrics.json').read_text())}}
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'output':str(a.output),'bytes':sum(r['bytes']for r in files),'manifest_sha256':sha(a.output/'manifest.json'),'elapsed_seconds':time.monotonic()-start}))


if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument('--'+name,type=Path,required=True)for name in('experiment','baseline','video','scene','vendor','output')];build(p.parse_args())
