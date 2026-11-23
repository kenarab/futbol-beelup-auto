"""Flat local report for the photographic-background/sparse-actor pilot."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from optical_sweep import digest

def build(source,video,output):
    s=json.loads((source/'summary.json').read_text());scene=s['scene']
    if min(scene['vertices_per_player'])<10:raise ValueError('A player is missing from the trial')
    if not s['within500MB_projection']:raise ValueError('The pilot exceeds the target projection')
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(source/'package/preview.mp4',output/'replay.mp4')
    shutil.copyfile(source/'actors.jpg',output/'masks.jpg')
    shutil.copyfile(source/'package/background.jpg',output/'background.jpg')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-threads','2','-ss','1500','-i',str(video),'-frames:v','75','-an',
                    '-vf','scale=512:512','-fps_mode','passthrough','-c:v','libx264','-threads','2','-preset','fast','-crf','22',
                    '-pix_fmt','yuv420p','-video_track_timescale','90000','-movflags','+faststart',str(output/'original.mp4')],check=True,capture_output=True,timeout=120)
    for name in ('replay.mp4','original.mp4'):
        m=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames,duration','-of','json',str(output/name)]))['streams'][0]
        if m['nb_read_frames']!='75' or abs(float(m['duration'])-3.17)>.02:raise ValueError('Reference timing mismatch')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(output/name),'-f','null','-'],capture_output=True,check=True,timeout=60)
    page=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fútbol · fondo fotográfico y actores 3D</title>
<style>body{{font:16px system-ui,sans-serif;color:#203028;background:#f5f6f0;max-width:1200px;margin:auto;padding:2rem 1rem;line-height:1.5}}h1{{font-size:1.8rem;font-weight:550}}h2{{font-size:1.2rem;font-weight:550;margin-top:2rem}}a{{color:#365f43}}.row{{display:flex;gap:1rem;flex-wrap:wrap}}figure{{flex:1;margin:0;min-width:280px}}video,img{{width:100%;background:#182019}}p{{max-width:95ch}}figcaption,small{{color:#5d6d60;font-size:.9rem}}.measure{{border-top:1px solid #cdd7c9;border-bottom:1px solid #cdd7c9;padding:1rem 0}}strong{{font-weight:600}}</style>
<a href="../../reports">Informes de proyectos</a><p>Fútbol · experimento · 23/11/2026</p><h1>Fondo fotográfico; 3D sólo para lo que importa</h1>
<p>Esta prueba sigue tu indicación: guardar una foto del fondo y ajustar su vista según el ángulo. Sólo jugadores, pelota candidata y arcos tienen geometría 3D. Es una aproximación visible de tres segundos; <strong>los 15 minutos todavía no están convertidos</strong>.</p>
<p class="measure"><strong>{s['total_package_bytes']/1000:.0f} KB</strong> de paquete local, incluido el MP4. Proyección desde este fragmento: <strong>{s['nominal900s_projection_bytes']/1e6:.0f} MB para 15 minutos</strong>, frente al objetivo de 500 MB. Es una estimación, no un resultado del partido completo.</p>
<div class="row"><figure><video controls muted loop playsinline preload="metadata" src="replay.mp4"></video><figcaption>Foto de fondo ajustada al ángulo, superficies de jugadores en 3D, arcos geométricos y pelota candidata. Cámara con un movimiento lateral pequeño; vista Pannini.</figcaption></figure>
<figure><video controls muted loop playsinline preload="metadata" src="original.mp4"></video><figcaption>Los mismos 75 cuadros originales, conservando sus tiempos. Fuente 1500–1503,17 s, aproximadamente 20:25 del partido37434351. El original tiene un salto de 0,2 s en sus marcas de tiempo, que se preservó.</figcaption></figure></div>
<h2>Qué contiene el paquete</h2><p>Una fotografía de fondo, {scene['vertices']} vértices para las superficies visibles de los diez jugadores y sus movimientos, datos de la pelota, arcos almacenados una sola vez, calibración y video de revisión. No guarda mapas de profundidad del fondo por cuadro. Colores simplificados y geometría local cuantizada: error numérico máximo {scene['quantization_max_error_m']*1000:.2f} mm en esta prueba; eso no mide la precisión física.</p>
<p>Los datos 3D completos de esta prueba quedan localmente en <code>photo-actors-final-20261123/package</code>. Esta página publica sólo las vistas para revisar, sin subir diagnósticos densos.</p>
<h2>Lo que necesita revisión</h2><p>Los cuerpos son superficies visibles apoyadas en la posición estimada de los pies, con relieve acotado de la reconstrucción GPU existente; no son cuerpos completos. Las formas se mueven con correspondencias de imagen y aún pueden deformarse. Las máscaras iniciales usaron rectángulos del agente; dos jugadores lejanos necesitaron contornos manuales. Esto todavía no demuestra segmentación automática ni eliminación perfecta de sombras.</p>
<p>La pelota tuvo candidato en {s['ball_visible_frames']} de 75 cuadros; no es una medición de aciertos. Su altura se supuso cercana al suelo. La foto del fondo incluye relleno visual para borrar figuras y postes; los originales se conservaron intactos.</p>
<div class="row"><figure><img src="masks.jpg" alt="Máscaras de las superficies visibles de los jugadores"><figcaption>Máscaras iniciales, para revisar ropa oscura, piernas y separación de sombras.</figcaption></figure><figure><img src="background.jpg" alt="Foto de fondo preparada para la vista"><figcaption>Fondo fotográfico preparado; no es un modelo de profundidad de la cancha.</figcaption></figure></div>
<h2>Tiempo y recursos de esta prueba</h2><p>La reconstrucción neuronal ya se había calculado en la GPU. Esta etapa reutilizó esos datos y tardó {s['wall_seconds']:.1f} segundos en CPU, con unos {s['peak_rss_bytes']/1024**2:.0f} MiB de RAM. La fluidez, los movimientos, las sombras y el tamaño durante 15 minutos siguen pendientes de validación. No hubo otra inferencia GPU ni cambio de cuotas.</p>
<p><a href="../futbol-gpu-benchmark-20261123/index.html">Medición anterior del modelo GPU</a>: el archivo denso de 52 GB queda descartado como formato de producción.</p></html>'''
    (output/'index.html').write_text(page)
    mime={'.html':'text/html','.mp4':'video/mp4','.jpg':'image/jpeg'}
    files=[{'name':p.name,'mime':mime[p.suffix],'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(output.iterdir()) if p.is_file()]
    manifest={'title':'Fondo fotográfico y actores3D · ensayo compacto','group':'Fútbol','files':files,
              'summary_sha256':digest(source/'summary.json'),'code_sha256':digest(Path(__file__)),'publication':'PENDING Nexo registration'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'bundle':str(output),'manifest_sha256':digest(output/'manifest.json'),'files':len(files),'bytes':sum(f['bytes'] for f in files)}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','video','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();build(a.source,a.video,a.output)
