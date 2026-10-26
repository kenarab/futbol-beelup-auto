"""Build a fixed pilot report from completed videos; no inference or publication."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import cv2
import numpy as np


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_output_contract(result):
    if result['status'] != 'completed' or len(result['clips']) != 3:
        raise ValueError('Report requires three completed clips')
    for index, clip in enumerate(result['clips']):
        name = 'clip-%02d' % index
        expected = {name+'-'+label+'.mp4' for label in ('reference', 'x2plus')}
        expected.update(name+'-'+label+'-'+str(frame)+'.png'
                        for label in ('reference', 'x2plus') for frame in (0, 49))
        if (clip['name'] != name or clip['status'] != 'completed'
                or len(clip['frames']) != 50 or len(clip['outputs']) != 6
                or {item['file'] for item in clip['outputs']} != expected):
            raise ValueError('Incomplete or unexpected clip outputs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = json.loads((args.run/'run.json').read_text())
    validate_output_contract(result)
    cv2.setNumThreads(2)
    probes = {}
    for clip in result['clips']:
        for item in clip['outputs']:
            path = args.run/item['file']
            if path.is_symlink() or not path.is_file() or digest(path) != item['sha256']:
                raise ValueError('Changed output')
            if path.suffix == '.mp4':
                probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error',
                    '-select_streams', 'v:0', '-show_entries',
                    'stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames,duration',
                    '-of', 'json', str(path)], text=True))['streams'][0]
                if (probe['codec_name'], probe['pix_fmt'], probe['width'], probe['height'],
                    probe['r_frame_rate'], probe['nb_frames']) != ('h264', 'yuv420p', 1280, 720, '25/1', '50'):
                    raise ValueError('Unexpected video format/count')
                if abs(float(probe['duration'])-2) > .001:
                    raise ValueError('Unexpected duration')
                probes[path.name] = probe
    if len(probes) != 6:
        raise ValueError('Expected six verified videos')
    args.output.mkdir(parents=True, exist_ok=False)
    for clip in result['clips']:
        for item in clip['outputs']:
            shutil.copyfile(args.run/item['file'], args.output/item['file'])
    style = '''body{font:17px/1.6 system-ui;background:#101823;color:#e6edf5;max-width:1500px;margin:auto;padding:24px}a{color:#8dccff}h1{line-height:1.2}video,img{width:100%;height:auto;display:block}figure{margin:16px 0}section{padding:18px;border:1px solid #344961;border-radius:10px;background:#192637;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}figcaption,.muted{color:#b7c5d5}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px;border-bottom:1px solid #344961}@media(max-width:700px){body{padding:12px}.grid{grid-template-columns:1fr}}'''
    body = '<nav><a href="/reports">← Informes por proyecto</a> · <a href="/media/futbol-pannini-roi-order/results.html">Comparación previa de órdenes</a></nav><p>FÚTBOL · VERSIÓN 2 · 25/10/2026</p><h1>Pannini del encuadre → x2plus, ahora en movimiento</h1>'
    body += '<section><p>Tres intervalos del primer partido del corpus (14/09/2026), cada uno con 50 fotogramas consecutivos. Corrección Pannini y Real-ESRGAN x2plus ejecutados en la RTX 3060 por la cola de Nexo. Encuadre central fijo: no sigue la pelota.</p><p>La referencia tiene la misma corrección y usa Lanczos para ampliar, sin red neuronal. Cada exportación dura 2 segundos a 25 fps y no tiene audio. Los tiempos originales de cada fotograma se conservaron en la evidencia; el original tiene frecuencia variable.</p><p><strong>Pendiente de tu validación visual.</strong> Revisar pelota, contornos de jugadores, líneas, bloques y parpadeo de textura. x2plus procesa cada imagen de forma independiente y no aplica estabilización temporal.</p></section>'
    all_frames = [frame for clip in result['clips'] for frame in clip['frames']]
    mean = statistics.mean(f['pipeline_seconds'] for f in all_frames)
    body += '<h2>Procesamiento medido</h2><table><tr><th>Trabajo</th><th>Resultado</th></tr>'
    metrics = [('Fotogramas con x2plus', '150'), ('Tiempo total del worker', f"{result['elapsed_seconds']:.2f} s"),
        ('Media de corrección + x2plus por fotograma', f'{mean:.3f} s'),
        ('Pico RAM del proceso principal', f"{result['peak_rss_kib']/1024:.0f} MiB"),
        ('Pico reservado por el asignador CUDA', f"{result['cuda_peak_reserved_bytes']/1024**2:.0f} MiB")]
    for label, value in metrics:
        body += '<tr><td>'+label+'</td><td>'+value+'</td></tr>'
    body += '</table><p class="muted">La media por fotograma incluye geometría, red, transferencias y ensamblado. El total incluye carga, referencias y exportación. La codificación H.264 usa CPU; los picos RAM no suman los procesos FFmpeg y el contador CUDA no incluye todo el controlador. Estos ejemplos breves no establecen rendimiento de un partido completo.</p>'
    for index, clip in enumerate(result['clips']):
        name = clip['name']
        first, last = clip['frames'][0]['source_pts'], clip['frames'][-1]['source_pts']
        clock = ('20:20', '20:25', '20:29:30')[index]
        body += f'<h2>Ejemplo {index+1} · cerca de {clock}</h2><p>Tiempo del original: {first:.3f}–{last:.3f} s. Horario aproximado de grabación.</p><div class="grid">'
        for label, title in [('reference', 'Referencia · Pannini + Lanczos'), ('x2plus', 'Versión 2 · Pannini + x2plus')]:
            file = name+'-'+label+'.mp4'
            body += '<figure><video controls playsinline loop muted preload="metadata" poster="'+name+'-'+label+'-0.png"><source src="'+file+'" type="video/mp4"></video><figcaption>'+title+' · <a href="'+file+'">abrir video</a></figcaption></figure>'
        body += '</div>'
        x, y = ((810, 220), (440, 260), (880, 80))[index]
        width, height = 384, 320
        canvas = np.full((2*(height+40), 2*width, 3), 22, dtype=np.uint8)
        for row, frame_number in enumerate((0, 49)):
            for col, label in enumerate(('reference', 'x2plus')):
                image = cv2.imread(str(args.output/(name+'-'+label+'-'+str(frame_number)+'.png')))
                top = row*(height+40)
                canvas[top+40:top+40+height, col*width:(col+1)*width] = image[y:y+height, x:x+width]
                text = ('Lanczos' if col == 0 else 'x2plus')+' / frame '+str(frame_number)
                cv2.putText(canvas, text, (col*width+8, top+27), cv2.FONT_HERSHEY_SIMPLEX, .62, (240,240,240), 1)
        detail = name+'-detail.png'
        if not cv2.imwrite(str(args.output/detail), canvas):
            raise OSError('Detail write failed')
        body += '<figure><a href="'+detail+'"><img src="'+detail+'" alt="Detalles alineados de primer y último fotograma"></a><figcaption>Detalle a 1:1, antes de la compresión de video. Referencia a la izquierda y x2plus a la derecha. Primer y último fotograma.</figcaption></figure><p>'
        for frame_number in (0, 49):
            for label in ('reference', 'x2plus'):
                file = name+'-'+label+'-'+str(frame_number)+'.png'
                body += '<a href="'+file+'">PNG '+html.escape(label)+' '+str(frame_number)+'</a> · '
        body += '</p>'
    body += '<section><h2>Alcance de estas pruebas</h2><p>La lente y la orientación son las mismas hipótesis provisionales del informe previo. El encuadre puede dejar una jugada fuera del área visible. No se detectaron goles, jugadas ni identidades en este piloto. No hay referencia de alta resolución real para distinguir detalle recuperado de textura generada. Los MP4 usan H.264 CRF16; los PNG enlazados conservan el resultado sin esa compresión.</p></section>'
    body += '<p><a href="https://github.com/xinntao/Real-ESRGAN/blob/a4abfb2979a7bbff3f69f58f58ae324608821e27/realesrgan/utils.py">Real-ESRGAN y procesamiento por bloques</a> · <a href="https://hugin.sourceforge.io/docs/manual/The_General_Panini_Projection.html">Proyección Pannini</a>.</p>'
    page = '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fútbol · versión 2 en video</title><style>'+style+'</style></head><body>'+body+'</body></html>'
    (args.output/'report.html').write_text(page)
    evidence = dict(probes=probes, mean_pipeline_seconds=mean,
        worker_seconds=result['elapsed_seconds'],
        files={p.name: digest(p) for p in sorted(args.output.iterdir())})
    # Machine evidence stays beside the run, outside the web allowlist.
    (args.run/'viewing-export-verification.json').write_text(json.dumps(evidence, indent=2)+'\n')
    print(json.dumps(dict(files=len(evidence['files']), videos=len(probes),
                         mean_pipeline_seconds=mean, worker_seconds=result['elapsed_seconds'])))


if __name__ == '__main__':
    main()
