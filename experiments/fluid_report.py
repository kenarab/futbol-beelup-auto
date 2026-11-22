"""Package the bounded gameplay trials as a local, static Nexo report."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import time

import cv2
import numpy as np
from optical_sweep import digest


def check_video(path,width=720,height=540):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
        '-show_entries','stream=width,height,nb_read_frames,r_frame_rate,duration','-of','json',str(path)]))['streams'][0]
    if (int(info['nb_read_frames'])!=100 or info['r_frame_rate']!='25/1' or info['width']!=width
            or info['height']!=height or abs(float(info['duration'])-4)>.001):raise ValueError(f'Invalid video: {info}')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(path),'-f','null','-'],
                   check=True,capture_output=True,timeout=60)
    return info


def build(first,second,raw,output):
    start=time.monotonic();output.mkdir(parents=True,exist_ok=False);cv2.setNumThreads(4)
    for folder,name,target in ((second,'fixed','principal'),(second,'flow','flow'),(second,'source','reference'),(first,'fixed','posterized')):
        shutil.copyfile(folder/(name+'.mp4'),output/(target+'.mp4'))
    command=['ffmpeg','-nostdin','-hide_banner','-v','error','-n','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','720x540','-framerate','25','-i','pipe:0','-an',
        '-vf','scale=360:270:flags=area,scale=720:540:flags=neighbor',
        '-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(output/'toon.mp4')]
    frames=np.memmap(raw,dtype='uint8',mode='r',shape=(100,540,720,3))
    styled=bytearray()
    for frame in frames:styled.extend(cv2.stylization(frame,sigma_s=40,sigma_r=.25).tobytes())
    subprocess.run(command,input=bytes(styled),check=True,capture_output=True,timeout=120)
    del styled,frames
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-v','error','-n','-i',str(output/'principal.mp4'),
        '-i',str(output/'flow.mp4'),'-filter_complex','[0:v][1:v]hstack=inputs=2[v]','-map','[v]',
        '-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',
        str(output/'comparison.mp4')],check=True,capture_output=True,timeout=120)
    probes={p.name:check_video(p,1440 if p.name=='comparison.mp4' else 720) for p in output.glob('*.mp4')}
    for name in ('principal','toon'):
        cap=cv2.VideoCapture(str(output/(name+'.mp4')));cap.set(cv2.CAP_PROP_POS_FRAMES,40);ok,frame=cap.read();cap.release()
        if not ok or not cv2.imwrite(str(output/(name+'.jpg')),frame,[cv2.IMWRITE_JPEG_QUALITY,88]):raise ValueError('Poster failed')
    a=json.loads((first/'manifest.json').read_text());b=json.loads((second/'manifest.json').read_text())
    document=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fútbol · jugada fluida con cámara 3D</title>
<style>body{{font:17px/1.5 system-ui,sans-serif;color:#27352c;background:#f8faf6;max-width:1160px;margin:28px auto;padding:0 18px}}
h1{{font-size:1.7rem}}h2{{font-size:1.2rem;margin-top:2rem}}video{{width:100%;max-height:75vh;background:#161e19}}
p{{max-width:95ch}}summary{{cursor:pointer}}.small{{font-size:.9rem;color:#536357}}a{{color:#48674e}}</style>
<h1>Una jugada con movimiento continuo</h1>
<p>Cuatro segundos del partido, con <b>100 cuadros reales del original</b>, reproducidos a 25 cuadros por segundo.
La cámara se mueve suavemente desde una posición un poco más alta. Los personajes y la pelota usan cada cuadro del video;
la profundidad procede de las ocho estimaciones del consenso, interpoladas entre sí.</p>
<h2>Prueba principal · cámara elevada y aspecto pixelado</h2>
<p>Conserva los colores del partido y usa una resolución de presentación de 360×270, ampliada a 720×540.
En las muestras revisadas conserva mejor las siluetas que la variante con flujo; no es una medición de precisión 3D.</p>
<video controls loop playsinline preload="metadata" poster="principal.jpg" src="principal.mp4"></video>
<h2>Acabado más parecido a un dibujo</h2>
<p>La misma geometría, cámara y secuencia, con colores suavizados y contornos. No agrega acciones ni poses de jugadores.</p>
<video controls loop playsinline preload="metadata" poster="toon.jpg" src="toon.mp4"></video>
<details><summary>Comparar las dos formas de actualizar la profundidad</summary>
<p>Izquierda: interpolación entre cuadros del consenso. Derecha: esa interpolación guiada por el desplazamiento de la imagen.
Ambas usan la misma cámara y los mismos cuadros reales. El flujo puede producir huecos o deformaciones en los bordes de los jugadores.</p>
<video controls loop playsinline preload="metadata" src="comparison.mp4"></video></details>
<details><summary>Referencia del movimiento original y primera prueba</summary>
<p>Referencia corregida y pixelada desde el punto de filmación, sin desplazar la cámara:</p>
<video controls loop playsinline preload="metadata" src="reference.mp4"></video>
<p>Primera prueba: movimiento conservado, pero el recorte de colores genera manchas grandes en la cancha:</p>
<video controls loop playsinline preload="metadata" src="posterized.mp4"></video></details>
<details><summary>Tiempos, comprobaciones y límites</summary>
<p>Partido 37434351. Primer cuadro fuente: {b['native_pts'][0]:.3f}s; último: {b['native_pts'][-1]:.3f}s.
Las ocho imágenes usadas para la profundidad se emparejaron exactamente con cuadros decodificados (diferencia RGB cero).
El original tiene intervalos variables de 27–51 ms; la salida conserva los 100 cuadros en orden y regulariza su presentación a 25fps.
El mayor desplazamiento temporal frente a esa cadencia es {1000*b['native_cadence']['max_absolute_cfr_drift']:.0f}ms.</p>
<p>Primera tanda completa: {a['elapsed_seconds']:.1f}s de CPU. Segunda: {b['elapsed_seconds']:.1f}s,
reutilizando sus flujos. Incluyen captura, preparación, renderizado y tres codificaciones; excluyen la inferencia previa de MoGe2.
No se volvió a ejecutar el modelo, ni se hizo upscaling o trabajo GPU en estas tandas.</p>
<p>Las superficies se dibujan conectadas en una grilla de 512×512, a partir de profundidad más espaciada.
La cámara virtual y la profundidad entre estimaciones son inferidas; no equivalen a nuevas observaciones.
Se descartan triángulos que cruzan grandes saltos de profundidad; algunos bordes conservan errores y huecos.
No hay reconstrucción validada de cuerpos, seguimiento verificado de pelota, resultado de partido ni identificación de personas.
La baja resolución y el acabado gráfico reducen detalle visual; no se verificó anonimización.</p>
<p>Todos los MP4: 100 cuadros, cuatro segundos, decodificación completa comprobada.
El muestreo visual y estas comprobaciones no reemplazan tu evaluación de la fluidez.
Informe local sin recursos externos. SPEC: FE-003-fluid-gameplay.</p></details></html>'''
    (output/'index.html').write_text(document)
    mime={'.html':'text/html','.mp4':'video/mp4','.jpg':'image/jpeg'}
    files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':digest(p),'mime':mime[p.suffix]} for p in sorted(output.iterdir())]
    if any(f['bytes']>8<<20 for f in files):raise ValueError('Nexo resource limit exceeded')
    manifest={'schema':'fluid-gameplay-report/1','entrypoint':'index.html','files':files,'video_checks':probes,
        'source_manifests':[{'path':str(p/'manifest.json'),'sha256':digest(p/'manifest.json')} for p in (first,second)],
        'styling':'OpenCV stylization sigma_s40 sigma_r0.25, presentation only, applied once per real-frame render',
        'elapsed_seconds':time.monotonic()-start,'stylization_command':command,'acceptance':'owner visual review pending'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'output':str(output),'manifest_sha256':digest(output/'manifest.json'),'elapsed_seconds':manifest['elapsed_seconds'],
                      'files':len(files),'bytes':sum(f['bytes'] for f in files)},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('first','second','raw','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();build(args.first,args.second,args.raw,args.output)
