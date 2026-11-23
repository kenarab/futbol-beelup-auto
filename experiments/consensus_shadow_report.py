"""Static corrective comparison of the SAME consensus illustration before/after shadows."""
import argparse
import json
from pathlib import Path
import subprocess

from optical_sweep import digest


def build(source):
    s=json.loads((source/'summary.json').read_text());out=source/'report'
    rows=s['shadow']['rows'];removed=[row['removed_ground_pixels'] for row in rows]
    if s['status']!='completed' or len(rows)!=100 or any(row['protected_changes'] or row['outside_mask_changes'] for row in rows):
        raise ValueError('Source/body/consensus invariants failed')
    color_only=s.get('geometry_policy','').startswith('all')
    if color_only and any(row['range_changes'] for row in rows):raise ValueError('Frozen consensus changed')
    geometry_text=('Toda la geometría de consenso queda idéntica; sólo cambia el color de los píxeles aceptados como sombra.' if color_only
                   else 'Sólo las superficies de las sombras aceptadas se apoyan sobre un piso estimado; el resto del consenso queda intacto.')
    plane_text=('Se estimó un plano del consenso sólo para delimitar piso, sin cambiar la geometría.' if color_only
                else 'El piso usado es un plano estimado del consenso.')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(out/'before.mp4'),'-i',str(out/'after.mp4'),
                    '-filter_complex','[0:v][1:v]hstack=inputs=2[v]','-map','[v]','-an',
                    '-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p',
                    '-movflags','+faststart',str(out/'comparison.mp4')],check=True,capture_output=True,timeout=120)
    masks=''.join(f'<figure><img src="mask-{i}.jpg" alt="Sombra reemplazada en naranja, cuadro {i}"><figcaption>Cuadro {i}; mismo instante fuente.</figcaption></figure>' for i in (0,25,50,75,99))
    page=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fútbol · retoma del consenso ilustrado · sombras</title>
<style>body{{font:16px system-ui,sans-serif;color:#26362b;background:#f7f8f1;max-width:1300px;margin:auto;padding:1.5rem;line-height:1.5}}h1{{font-size:1.7rem;font-weight:550}}h2{{font-size:1.15rem;margin-top:2rem}}a{{color:#446b49}}video,img{{width:100%;background:#172019}}.row{{display:flex;gap:1rem;flex-wrap:wrap}}figure{{flex:1;min-width:230px;margin:0}}figcaption,small{{font-size:.88rem;color:#60705d}}p{{max-width:100ch}}.measure{{padding:.8rem 0;border-block:1px solid #cdd7c5}}</style>
<a href="../../reports">Informes de proyectos</a><h1>Retomo el consenso y el dibujo: prueba de sombras</h1>
<p>Esta comparación conserva la reconstrucción del <a href="../futbol-optical-sweep-20261122/report.html">barrido con consenso</a>, los colores reales de cada cuadro, su cámara y el <a href="../futbol-fluid-gameplay-20261122/index.html">acabado ilustrado anterior</a>. La modificación se limita a sombras candidatas del piso, protegiendo cuerpos y pelota. {geometry_text}</p>
<p><strong>Es la misma prueba de cuatro segundos, no los quince minutos corregidos.</strong> Fuente {s['source_first']:.3f}–{s['source_last']:.3f}s del partido37434351; es entrada en calor según el inicio informado. Sirve para revisar la corrección antes de ampliarla.</p>
<h2>Izquierda: ilustración anterior · derecha: corrección candidata</h2>
<video controls loop playsinline preload="metadata" src="comparison.mp4"></video>
<div class="row"><figure><video controls loop playsinline preload="metadata" poster="before.jpg" src="before.mp4"></video><figcaption>El mismo archivo ilustrado que se publicó antes, conservado sin cambios.</figcaption></figure><figure><video controls loop playsinline preload="metadata" poster="after.jpg" src="after.mp4"></video><figcaption>Mismo acabado. {geometry_text}</figcaption></figure></div>
<p class="measure">100 cuadros conservados. Entre {min(removed)} y {max(removed)} píxeles de sombra reemplazados por cuadro en la fuente512×512. <strong>Cero cambios en RGB/profundidad de las regiones protegidas y fuera de la máscara, antes del acabado.</strong> Es una comprobación sobre las máscaras usadas, no prueba de que toda la segmentación sea correcta.</p>
<h2>Dónde se retiraron sombras</h2><p>Naranja: píxeles aceptados para reemplazo. Estas imágenes están en el original fisheye para que se pueda inspeccionar la máscara sin confundirla con el movimiento de la cámara.</p><div class="row">{masks}</div>
<h2>Qué queda pendiente</h2><p>Se conservan los píxeles de ropa verde y negra mediante máscaras de personas y protección conservadora cuando la máscara falta. El verde no se elimina por parecerse al pasto. Tu observación de una remera verde en el equipo negro quedó registrada como probable, sin inventar identidad ni recolorear personas. No se publican asignaciones de equipo automáticas como verdad.</p>
<p>Las máscaras todavía pueden fallar; algunas sombras quedan cerca de partes protegidas. En esta prueba se dejó intacta la banda superior del original, donde están los jugadores más lejanos. {plane_text} El fondo proviene de imágenes de la misma cámara. No se confirmó el origen físico de los focos ni se demostró eliminación de sombras en toda la cancha. El acabado puede cambiar contornos porque actúa sobre los colores vecinos. La calidad visual y la extensión al partido siguen pendientes.</p>
<p>Preparación/render/acabado/verificación CPU: {s['wall_seconds']:.1f}s. La nueva inferencia GPU sólo produjo máscaras para proteger personas; no cambió los ocho cuadros de profundidad de consenso. Originales y versiones anteriores conservados.</p></html>'''
    (out/'index.html').write_text(page)
    for path in out.glob('*.mp4'):
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames,duration','-of','json',str(path)]))['streams'][0]
        if probe['nb_read_frames']!='100' or abs(float(probe['duration'])-4)>.001:raise ValueError('Comparison timing mismatch')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(path),'-f','null','-'],check=True,capture_output=True,timeout=60)
    mime={'.html':'text/html; charset=utf-8','.mp4':'video/mp4','.jpg':'image/jpeg'}
    files=[{'name':p.name,'bytes':p.stat().st_size,'sha256':digest(p),'mime':mime[p.suffix]} for p in sorted(out.iterdir()) if p.name!='manifest.json']
    if any(row['bytes']>8<<20 for row in files):raise ValueError('Nexo per-file limit')
    manifest={'title':'Consenso ilustrado · corrección candidata de sombras','group':'Fútbol','files':files,
              'summary_sha256':digest(source/'summary.json'),'source_frames':100,'source_interval':[s['source_first'],s['source_last']],
              'preserved':'same eight consensus keys, current RGB, camera and drawing finish; protected and outside-mask source RGB/range bit-identical',
              'geometry_policy':s.get('geometry_policy'),
              'scope':'local4s regression, pre-kickoff, not900s delivery','acceptance':'owner visual review pending'}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'bundle':str(out),'manifest_sha256':digest(out/'manifest.json'),'files':len(files),'bytes':sum(row['bytes'] for row in files)}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);a=p.parse_args();build(a.source)
