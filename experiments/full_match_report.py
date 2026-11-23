"""Build the local report only from a complete, decoded fifteen-minute export."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess

from optical_sweep import digest


def build(source, detections, output):
    metrics = json.loads((source / 'export-metrics.json').read_text())
    gpu = json.loads((detections / 'metrics.json').read_text())
    if (metrics['status'] != 'completed' or metrics['duration'] != 900
            or not metrics['full_window'] or metrics['frames'] < 20000
            or gpu['status'] != 'completed' or gpu['frames'] != 1800):
        raise ValueError('A completed full-window export and detector are required')
    package = source / 'package'
    for row in metrics['files']:
        path = package / row['name']
        if path.stat().st_size != row['bytes'] or digest(path) != row['sha256']:
            raise ValueError('Export changed after completion: ' + row['name'])
    with gzip.open(package / 'timeline.jsonl.gz', 'rt') as handle:
        timeline = [json.loads(line) for line in handle]
    if ([row['index'] for row in timeline] != list(range(metrics['frames']))
            or any(a['source_pts'] >= b['source_pts'] for a, b in zip(timeline, timeline[1:]))
            or timeline[0]['source_pts'] != metrics['source_first_pts']
            or timeline[-1]['source_pts'] != metrics['source_last_pts']):
        raise ValueError('Incomplete or unordered source timestamp mapping')
    movie = package / 'match-2015-2030.mp4'
    appearance = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
        '-show_entries', 'stream=duration,nb_read_frames', '-of', 'json',
        str(package / 'appearance.mp4')], timeout=180))['streams'][0]
    if (int(appearance['nb_read_frames']) != metrics['frames']
            or abs(float(appearance['duration']) - 900) > .05):
        raise ValueError('Appearance texture lost frames or duration')
    decode = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2',
                             '-i', str(movie), '-f', 'null', '-'],
                            capture_output=True, timeout=240)
    if decode.returncode or decode.stderr.strip():
        raise RuntimeError('Full video/audio decode failed: ' + decode.stderr.decode(errors='replace'))
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_type,codec_name,duration,width,height:format=duration,size',
        '-of', 'json', str(movie)], timeout=30))
    if not any(row['codec_type'] == 'audio' for row in probe['streams']):
        raise ValueError('Original-window audio missing')
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(movie, output / movie.name)
    for seconds in (120, 450, 780):
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-threads', '2',
                        '-ss', str(seconds), '-i', str(movie), '-frames:v', '1',
                        '-q:v', '3', str(output / f'frame-{seconds}.jpg')],
                       capture_output=True, check=True, timeout=30)
    samples = gpu['samples']
    peak_vram = max(row['process_vram_mib'] for row in samples)
    total = metrics['package_bytes']
    movie_mb = movie.stat().st_size / 1e6
    render_min = metrics['wall_seconds'] / 60
    resources_path = source / 'process-resources-summary.json'
    resources = json.loads(resources_path.read_text()) if resources_path.exists() else None
    sampled_ram = (f"<tr><td>RAM del conjunto de procesos de exportación</td><td>{resources['rss_sum_peak_bytes']/1024**3:.2f} GiB de suma RSS máxima muestreada cada 3 s; puede contar páginas compartidas más de una vez</td></tr>" if resources else '')
    figures = ''.join(f'<figure><img src="frame-{second}.jpg" alt="Vista reconstruida a los {second} segundos"><figcaption>{second//60:02d}:{second%60:02d} del video</figcaption></figure>' for second in (120, 450, 780))
    page = f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fútbol · 15 minutos completos · fondo fotográfico y jugadores</title>
<style>body{{font:16px system-ui,sans-serif;color:#24342a;background:#f6f6f1;max-width:1100px;margin:auto;padding:2rem 1rem;line-height:1.55}}h1{{font-size:1.8rem;font-weight:550}}h2{{font-size:1.2rem;margin-top:2rem}}a{{color:#3c6247}}video,img{{width:100%;background:#172019}}p{{max-width:85ch}}.measure{{padding:1rem 0;border-block:1px solid #d2d9cb}}.samples{{display:flex;gap:1rem;flex-wrap:wrap}}figure{{flex:1;min-width:260px;margin:0}}figcaption,small{{color:#5d6b60;font-size:.9rem}}table{{border-collapse:collapse;width:100%}}td,th{{padding:.5rem;text-align:left;border-bottom:1px solid #dce1d6}}code{{overflow-wrap:anywhere}}</style>
<a href="../../reports">Informes de proyectos</a><p>Fútbol · prueba completa · 23/11/2026</p>
<h1>20:15–20:30, los quince minutos completos</h1>
<p>Partido 37434351, grabación del 2 de noviembre. Vista Pannini con un movimiento lateral de cámara de hasta 8 cm y superficies fotográficas de jugadores colocadas en 3D. Conserva los {metrics['frames']:,} cuadros seleccionados del original y el audio de este tramo.</p>
<video controls playsinline preload="metadata" poster="frame-450.jpg" src="match-2015-2030.mp4"></video>
<p class="measure"><strong>15:00 · {movie_mb:.1f} MB de video</strong> · {total/1e6:.1f} MB del paquete completo, por debajo de 1 GB. <a href="match-2015-2030.mp4" download>Descargar video</a>.</p>
<h2>Qué cambió para conservar los jugadores</h2>
<p>Esta versión usa superficies RGB opacas en lugar de las máscaras que borraban partes de los cuerpos en la prueba anterior. Las personas sin seguimiento fiable siguen apareciendo en la imagen fotográfica. El fondo no tiene mapas de profundidad por cuadro; se guardan una fotografía, el video de apariencia y los datos de movimiento de las superficies.</p>
<p>Es una reconstrucción aproximada de las superficies visibles, no cuerpos completos. El movimiento de cámara es pequeño para limitar huecos y deformaciones. Esta página muestra un video renderizado; todavía no permite girar la cámara libremente durante los 15 minutos. Los arcos quedan como parámetros geométricos y apariencia original; las candidatas de pelota y sus alturas no están validadas.</p>
<div class="samples">{figures}</div>
<h2>Tiempo, memoria y espacio medidos</h2>
<table><tr><th>Etapa</th><th>Medición</th></tr>
<tr><td>Detección con CUDA en RTX 3060</td><td>{gpu['wall_seconds']:.1f} s, 1800 instantes y 5400 vistas</td></tr>
<tr><td>GPU de la detección</td><td>{peak_vram:.0f} MiB observados del proceso; {gpu['gpu_board_wh']:.2f} Wh de la placa durante el muestreo</td></tr>
<tr><td>RAM de la detección</td><td>{gpu['peak_rss_bytes']/1024**3:.2f} GiB de pico RSS</td></tr>
<tr><td>Proyección, superficies y exportación en CPU</td><td>{render_min:.2f} min; {metrics['peak_rss_bytes']/1024**2:.0f} MiB de pico del adaptador Python</td></tr>
{sampled_ram}<tr><td>Paquete local completo</td><td>{total/1e6:.1f} MB: apariencia, video final, movimiento, fondo y calibración</td></tr></table>
<p>Los tiempos de detección y exportación corresponden a las corridas completas exitosas. No incluyen desarrollo, pruebas fallidas, cola ni validación. La energía indicada mide la placa, no el equipo completo ni un costo monetario. La cifra de RAM del adaptador no suma los procesos de codificación y render.</p>
<h2>Qué falta validar</h2>
<p>No hay identificación personal, resultado del partido ni selección automática de jugadas. Se conserva toda la ventana solicitada aunque pueda incluir entrada en calor. Las sombras se conservan en la apariencia: todavía no hay una separación de sombras validada. Los rectángulos y posiciones aproximadas pueden producir bordes o duplicaciones; la conservación temporal no demuestra exactitud de la geometría o de las detecciones. Esta corrida no aplica Real-ESRGAN: conserva la información del original y usa el detector de fútbol, sin inferencia neuronal de profundidad por cuadro.</p>
<p>Comprobación técnica: duración de 900 s, recuento de {metrics['frames']:,} cuadros, tiempos originales ordenados y decodificación completa de video y audio sin errores. La aceptación visual sigue a cargo del autor.</p>
<p><a href="../futbol-photo-actors-20261123/index.html">Prueba anterior de tres segundos</a> · <a href="../futbol-gpu-benchmark-20261123/index.html">Medición anterior del modelo de profundidad</a></p></html>'''
    (output / 'index.html').write_text(page)
    (output / movie.name).chmod(0o400)
    mime = {'.html': 'text/html', '.mp4': 'video/mp4', '.jpg': 'image/jpeg'}
    files = [{'name': path.name, 'mime': mime[path.suffix], 'bytes': path.stat().st_size,
              'sha256': digest(path)} for path in sorted(output.iterdir())]
    manifest = {'title': '20:15–20:30 · quince minutos completos', 'group': 'Fútbol',
                'files': files, 'large_files': {movie.name: movie.stat().st_size},
                'export_metrics_sha256': digest(source / 'export-metrics.json'),
                'detector_metrics_sha256': digest(detections / 'metrics.json'),
                'generator_sha256': digest(Path(__file__)),
                'checks': {'full_decode': 'passed', 'frames': metrics['frames'],
                           'duration_seconds': 900, 'audio': True, 'timeline_rows': len(timeline),
                           'appearance_frames': int(appearance['nb_read_frames'])},
                'publication': 'PENDING Nexo registration; browser validation pending'}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'bundle': str(output), 'manifest_sha256': digest(output / 'manifest.json'),
                      'files': len(files), 'bytes': sum(row['bytes'] for row in files)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'detections', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    build(args.source, args.detections, args.output)
