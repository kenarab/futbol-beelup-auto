"""Static, local benchmark report. Publish its flat bundle through Nexo only."""
from __future__ import annotations
import argparse
import html
import json
from pathlib import Path
import shutil

from optical_sweep import digest

def build(pilot,archive,output):
    m=json.loads((pilot/'pilot-metrics.json').read_text())
    a=json.loads((archive/'archive-summary.json').read_text())
    t=json.loads((archive/'isolated-timing.json').read_text())
    if m['status']!='completed' or a['roundtrip']!='byte-identical' or len(m['frames'])!=2:raise ValueError('Incomplete benchmark')
    if a['pilot_metrics_sha256']!=digest(pilot/'pilot-metrics.json'):raise ValueError('Pilot changed')
    output.mkdir(parents=True,exist_ok=False)
    for item in a['images']:
        source=archive/item['name']
        if digest(source)!=item['sha256']:raise ValueError('Image hash changed')
        shutil.copyfile(source,output/item['name'])
    warm=sum(v['wall_seconds'] for v in m['views'][9:]);n=22500
    gpu_hours=warm*n/3600;fusion_hours=t['fusion_seconds']/2*n/3600;gzip_hours=t['gzip_seconds']/2*n/3600
    geometry_gb=a['gzip_bytes']/2*n/1e9
    vram=max(s.get('process_vram_mib',0) for s in m['samples'])/1024
    rss=max(m['peak_rss_bytes'],max(s.get('rss_bytes',0) for s in m['samples']))/1024**3
    raw_bytes=sum(x['bytes'] for x in m['files'])+(pilot/'pilot-metrics.json').stat().st_size
    cards=[('Proceso del piloto',f'{m["process_wall_seconds"]:.1f} s'),('Memoria GPU observada',f'{vram:.2f} GiB'),
           ('RAM del sistema observada',f'{rss:.2f} GiB'),('Archivo nativo, dos cuadros',f'{a["gzip_bytes"]/1e6:.2f} MB')]
    cards=''.join(f'<article><span>{html.escape(k)}</span><strong>{v}</strong></article>' for k,v in cards)
    samples=''
    for index,frame in enumerate(a['frames']):
        samples+=f'<section><h2>Fuente {frame["pts"]:g} s</h2><div class="samples"><figure><img src="source-{index}.jpg" alt="Fotograma original de la cámara fija"><figcaption>Original, sin upscaling ni limpieza de sombras.</figcaption></figure><figure><img src="depth-{index}.jpg" alt="Profundidad fusionada de las nueve vistas"><figcaption>Profundidad fusionada: negro significa sin reconstrucción válida. Escala de color común a ambos cuadros.</figcaption></figure></div></section>'
    page=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fútbol · medición 3D en GPU</title>
<style>body{{font:16px system-ui,sans-serif;background:#f4f5f0;color:#203028;max-width:1200px;margin:0 auto;padding:2rem 1.2rem;line-height:1.5}}a{{color:#345c45}}h1{{font-size:1.9rem;font-weight:550;margin:.7rem 0}}h2{{font-size:1.2rem;font-weight:550;margin-top:2rem}}p{{max-width:90ch}}.label{{color:#547446;font-size:.9rem}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.7rem;margin:1.6rem 0}}article{{border:1px solid #d3dbce;padding:1rem;background:#fcfcf8}}article span{{display:block;color:#59675b;font-size:.9rem}}strong{{display:block;font-size:1.45rem;font-weight:550}}table{{border-collapse:collapse;width:100%;max-width:900px}}td,th{{text-align:left;border-bottom:1px solid #d3dbce;padding:.7rem}}th{{font-weight:550}}.samples{{display:flex;gap:1rem;flex-wrap:wrap}}figure{{margin:0;flex:1;min-width:260px}}img{{width:100%;display:block}}figcaption,small{{font-size:.9rem;color:#59675b}}footer{{border-top:1px solid #d3dbce;margin-top:2rem;padding-top:1rem}}code{{overflow-wrap:anywhere}}</style>
<a href="../../reports">Informes de proyectos</a><p class="label">Fútbol · prueba medida · 23/11/2026</p><h1>Reconstrucción 3D: el modelo corrió en GPU</h1>
<p>Se completaron <b>dos cuadros y dieciocho vistas</b> con MoGe2 ViT-L, resolución máxima del modelo y geometría de precisión completa. Esto mide viabilidad y costo; <b>los 15 minutos todavía no están convertidos</b>. Las imágenes de abajo son cuadros aislados, no una prueba de fluidez del partido.</p>
<div class="cards">{cards}</div>
<h2>Qué se midió</h2><p>Partido 37434351, ventana solicitada 20:15–20:30. Cuadros originales en 900,04 y 1500 segundos. Nueve vistas de 1024 × 768 por cuadro, nivel 9 del modelo, sin reducir la resolución de salida. El estado partido/precalentamiento y la calidad geométrica todavía requieren revisión.</p>
<table><tr><th>Etapa o salida</th><th>Medición</th></tr>
<tr><td>Carga del modelo</td><td>{m['load_seconds']:.2f} s</td></tr><tr><td>Inferencia de nueve vistas, segundo cuadro</td><td>{warm:.2f} s</td></tr>
<tr><td>Dos cuadros, incluyendo exportación de diagnóstico</td><td>{m['wall_seconds']:.2f} s; proceso completo {m['process_wall_seconds']:.2f} s</td></tr>
<tr><td>Diagnóstico original: dos NPZ, dos PLY y registros</td><td>{raw_bytes/1e6:.1f} MB, conservados localmente</td></tr>
<tr><td>Fusión nativa de ambos cuadros en CPU</td><td>{t['fusion_seconds']:.2f} s</td></tr><tr><td>Compresión sin pérdida de la profundidad fusionada</td><td>{t['gzip_seconds']:.2f} s; {a['gzip_bytes']/1e6:.2f} MB</td></tr>
<tr><td>Energía de la placa durante la medición</td><td>{m['gpu_board_wh']:.3f} Wh; incluye actividad ajena, excluye el resto del equipo</td></tr></table>
<h2>Estimación para 15 minutos a 25 fps</h2><p>Proyección lineal desde sólo dos cuadros: 22 500 cuadros nominales. No es una medición de la campaña completa ni incluye toda la decodificación, coordinación y escritura.</p>
<table><tr><th>Componente</th><th>Estimación</th></tr><tr><td>Inferencia en GPU</td><td>{gpu_hours:.1f} horas</td></tr><tr><td>Fusión y compresión en CPU</td><td>{fusion_hours+gzip_hours:.1f} horas adicionales si se ejecutan en secuencia</td></tr><tr><td>Archivo nativo de profundidad fusionada</td><td>{geometry_gb:.1f} GB, más video original y metadatos</td></tr></table>
<p>El archivo compacto conserva los valores de profundidad fusionada en FP32, las marcas de tiempo y cuántas vistas contribuyen a cada punto. Se comprobó la recuperación byte por byte. Referencia el video original para el color; no conserva cada predicción, normal y textura redundante de las nueve vistas. Un MP4 para mirar sería una exportación aparte.</p>
<h2>Dónde queda</h2><p>Los archivos 3D grandes quedan en el disco local de experimentos de Fútbol. Nexo publica este informe y cuatro imágenes, no los diagnósticos de 340 MB ni una campaña de 52 GB. La cuota temporal de RAM se restauró a sus valores anteriores al terminar, con verificación de Nexo.</p>
{samples}<h2>Qué falta</h2><p>Validar geometría y sombras, preparar almacenamiento por bloques y revisar con Nexo el contrato completo de recursos y reanudación. La compactación no demuestra precisión física, continuidad temporal ni el origen de la iluminación. No se ejecutó otra inferencia al preparar este informe.</p>
<footer><small>Fuente del código GPU: <code>cc293d5c8a24b2505c9168857083617533b542a7</code>. Profundidad relativa/inferida; no se reconstruyen superficies ocultas. Informe local sin scripts ni dependencias externas.</small></footer></html>'''
    (output/'index.html').write_text(page)
    files=[{'name':p.name,'mime':'text/html' if p.suffix=='.html' else 'image/jpeg','bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(output.iterdir()) if p.is_file()]
    manifest={'group':'Fútbol','title':'Reconstrucción 3D en GPU · tiempo y tamaño','files':files,'source':str(archive),
              'pilot_metrics_sha256':digest(pilot/'pilot-metrics.json'),'archive_summary_sha256':digest(archive/'archive-summary.json'),
              'restoration_receipt':'Nexo commitca3fcc7,2/4/1 verified; no policy change in this report',
              'publication':'PENDING Nexo registration, not published by this adapter','code_sha256':digest(Path(__file__))}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'bundle':str(output),'manifest_sha256':digest(output/'manifest.json'),'files':len(files),'total_bytes':sum(x['bytes'] for x in files)}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('pilot','archive','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();build(a.pilot,a.archive,a.output)
