#!/usr/bin/env python3
"""Pack existing MoGe views for the CPU Rust comparison and export a local report.

No model inference. See docs/specs/FE-003-optical-sweep-comparison.md.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import struct
import subprocess
import time

import cv2
import numpy as np

TIMES = tuple(938 + i / 2 for i in range(8))
VIEWS = ('izquierda', 'lejos', 'centro', 'cerca', 'derecha',
         'lejos-izquierda', 'lejos-derecha', 'cerca-izquierda', 'cerca-derecha')
LABELS = ('Central', 'Barrido por zonas', 'Barrido con consenso')
WIDTH, HEIGHT, FRAMES = 1296, 324, 96


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            h.update(block)
    return h.hexdigest()


def stem(seconds: float) -> str:
    return f'rot-vitl9-{seconds:g}'


def pack(source: Path, lens_path: Path, target: Path) -> list[dict]:
    """Fixed, little-endian interchange; reserve output and validate every view."""
    lens = json.loads(lens_path.read_text())
    if lens['image_size'] != [1024, 1024]:
        raise ValueError('Pilot requires the saved 1024-square calibration')
    params = lens['params']
    rotations = None
    sources = []
    with target.open('xb', buffering=8 << 20) as stream:
        stream.write(b'FSWEEP01')
        stream.write(struct.pack('<6I', 8, 9, 518, 388, 256, 2))
        stream.write(struct.pack('<6d', *(params[k] for k in ('cx', 'cy', 'f', 'k1', 'k2')),
                                 lens['circle_radius']))
        stream.write(struct.pack('<d', 80.))
        last_flush = time.monotonic()
        for seconds in TIMES:
            npz = source / f'{stem(seconds)}.npz'
            metadata = source / f'{stem(seconds)}.json'
            info = json.loads(metadata.read_text())
            if info['time_s'] != seconds or info['size'] != [518, 388] or info['fov_x_deg'] != 80:
                raise ValueError(f'Unexpected source metadata: {metadata}')
            with np.load(npz, allow_pickle=False) as data:
                matrices = [data[f'{name}_R'] for name in VIEWS]
                for matrix in matrices:
                    if (matrix.shape != (3, 3) or not np.isfinite(matrix).all()
                            or not np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-5)
                            or not np.isclose(np.linalg.det(matrix), 1, atol=1e-5)):
                        raise ValueError('Invalid source rotation')
                if rotations is None:
                    rotations = matrices
                    for matrix in matrices:
                        stream.write(np.asarray(matrix, dtype='<f8').tobytes())
                elif not all(np.allclose(a, b, atol=1e-10) for a, b in zip(rotations, matrices)):
                    raise ValueError('View orientations changed between frames')
                stream.write(struct.pack('<d', seconds))
                for name in VIEWS:
                    points = data[f'{name}_pts'].astype(np.float32)
                    mask = data[f'{name}_mask']
                    image = data[f'{name}_img']
                    if (points.shape != (388, 518, 3) or mask.shape != (388, 518)
                            or image.shape != (388, 518, 3) or image.dtype != np.uint8):
                        raise ValueError('Unexpected source arrays')
                    ranges = np.linalg.norm(points, axis=-1).astype('<f4')
                    stream.write(ranges.tobytes())
                    stream.write(mask.astype('u1').tobytes())
                    stream.write(image.tobytes())
                if time.monotonic() - last_flush >= 3:
                    stream.flush()
                    last_flush = time.monotonic()
            sources.extend({'path': str(p), 'sha256': digest(p)} for p in (npz, metadata))
    sources.append({'path': str(lens_path), 'sha256': digest(lens_path)})
    return sources


def encode(raw: Path, target: Path, representative: Path | None = None) -> dict:
    expected = FRAMES * HEIGHT * WIDTH * 3
    if raw.stat().st_size != expected:
        raise ValueError(f'Incomplete raw video: {raw}')
    frames = np.fromfile(raw, dtype=np.uint8).reshape(FRAMES, HEIGHT, WIDTH, 3)
    for index, frame in enumerate(frames):
        for column, label in enumerate(LABELS):
            cv2.putText(frame, label, (column * 432 + 10, 18), cv2.FONT_HERSHEY_SIMPLEX,
                        .48, (235, 240, 235), 1, cv2.LINE_AA)
        cv2.putText(frames[index], f'{TIMES[index // 12]:g}s solicitado', (10, HEIGHT - 9),
                    cv2.FONT_HERSHEY_SIMPLEX, .4, (235, 240, 235), 1, cv2.LINE_AA)
    if representative is not None:
        ok = cv2.imwrite(str(representative), cv2.cvtColor(frames[48], cv2.COLOR_RGB2BGR))
        if not ok:
            raise RuntimeError('Cannot save representative frame')
    command = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
               '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', f'{WIDTH}x{HEIGHT}',
               '-framerate', '24', '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '2',
               '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(target)]
    subprocess.run(command, input=frames.tobytes(), stdout=subprocess.DEVNULL,
                   stderr=subprocess.PIPE, check=True, timeout=120)
    del frames
    probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
                            '-show_entries', 'stream=codec_name,width,height,nb_read_frames,duration,r_frame_rate',
                            '-of', 'json', str(target)], capture_output=True, check=True, timeout=30)
    stream = json.loads(probe.stdout)['streams'][0]
    if (int(stream['nb_read_frames']) != FRAMES or stream['width'] != WIDTH
            or stream['height'] != HEIGHT or abs(float(stream['duration']) - 4.) > .01
            or stream['r_frame_rate'] != '24/1'):
        raise ValueError(f'Unexpected encoded video: {stream}')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', '-i', str(target),
                    '-f', 'null', '-'], check=True, capture_output=True, timeout=60)
    return {'path': str(target), 'sha256': digest(target), 'bytes': target.stat().st_size,
            'probe': stream, 'full_decode': 'passed', 'command': command}


def data_uri(path: Path, kind: str) -> str:
    return f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def report(source: Path, output: Path, metrics: dict, manifest: dict) -> None:
    first = metrics['frame_metrics'][0]
    valid = first['source_grid_valid']
    central, wide, _ = first['covered']
    ratio = wide / central
    rows = ''.join(f'<tr><td>{f["requested_seconds"]:g}</td>'
                   f'<td>{100*f["covered"][0]/f["source_grid_valid"]:.1f}%</td>'
                   f'<td>{100*f["covered"][1]/f["source_grid_valid"]:.1f}%</td>'
                   f'<td>{100*f["consensus_median_abs_log_residual"]:.2f}%</td></tr>'
                   for f in metrics['frame_metrics'])
    thumbs = []
    with np.load(source / 'rot-vitl9-938.npz', allow_pickle=False) as data:
        for view in ('izquierda', 'centro', 'derecha'):
            ok, jpg = cv2.imencode('.jpg', cv2.cvtColor(data[f'{view}_img'], cv2.COLOR_RGB2BGR),
                                  [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ok:
                raise RuntimeError('Cannot encode source context')
            thumbs.append(f'<figure><img alt="Vista {view}" src="data:image/jpeg;base64,'
                          f'{base64.b64encode(jpg).decode()}"><figcaption>{view}</figcaption></figure>')
    document = f'''<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fútbol · barrido óptico y volumen</title>
<style>body{{font:17px/1.5 system-ui,sans-serif;max-width:1300px;margin:32px auto;padding:0 20px;color:#26332c;background:#fafbf8}}
h1{{font-size:1.7rem}}h2{{font-size:1.2rem;margin-top:2rem}}video{{width:100%;background:#141d19}}p{{max-width:95ch}}
.source{{display:flex;gap:12px}}figure{{margin:0;flex:1}}img{{width:100%}}figcaption{{font-size:.9rem}}
table{{border-collapse:collapse}}td,th{{padding:6px 20px 6px 0;text-align:left;border-bottom:1px solid #d8dfd7}}
summary{{cursor:pointer}}code{{font-size:.85em}}.new{{color:#45644b}}</style>
<h1>¿Qué aporta recorrer los ángulos del fisheye?</h1>
<p>Partido 37434351 · cuatro segundos solicitados del original (938–942 s).
Las tres columnas usan el mismo modelo MoGe2 y el mismo movimiento de cámara.
La geometría cambia dos veces por segundo; la cámara y el video, 24 veces por segundo.</p>
<p>En el primer cuadro, las vistas laterales amplían la cobertura desde <b>{100*central/valid:.1f}%</b>
hasta <b>{100*wide/valid:.1f}%</b> de las direcciones muestreadas del original:
<b>{ratio:.2f} veces</b> la cobertura central. Esto mide contexto incorporado, no precisión de profundidad.</p>
<h2>Recorrido de los ángulos</h2>
<p>Rotación de −40° a +40°, con una inclinación suave de ±15°, desde el centro óptico original.
Las columnas son: central · barrido por zonas · barrido con consenso.
Este recorrido muestra la cobertura: zonas y consenso conservan los mismos colores y direcciones,
por lo que se ven casi iguales al rotar desde el origen; el dibujo de los puntos puede variar en sus cruces.</p>
<video controls loop playsinline preload="metadata" src="{data_uri(output/'optical.mp4', 'video/mp4')}"></video>
<h2>Inspección del volumen estimado</h2>
<p>La cámara se desplaza lateralmente y mira hacia el centro de la escena. El recorrido es idéntico en las tres columnas.
Aquí sí se pueden comparar las diferencias de volumen entre zonas y consenso.
Los huecos permiten ver dónde falta superficie; no se rellenaron rincones ocultos.
Todavía no hay evidencia para declarar qué combinación estima mejor las distancias.</p>
<video controls loop playsinline preload="metadata" src="{data_uri(output/'inspection.mp4', 'video/mp4')}"></video>
<h2>Imágenes que aportan contexto</h2><div class="source">{''.join(thumbs)}</div>
<p>Estas son tres de las nueve vistas del primer cuadro, obtenidas del mismo fisheye.
El barrido por zonas conserva una estimación por dirección y elige la vista válida más cercana a su centro.
El <span class="new">barrido con consenso (propuesta)</span> alinea las escalas de las vistas con sus zonas compartidas
y combina sus distancias mediante la mediana. El ajuste se calcula en el primer cuadro y queda fijo.</p>
<details><summary>Mediciones y límites</summary>
<table><tr><th>Segundo solicitado</th><th>Cobertura central</th><th>Cobertura del barrido</th><th>Desacuerdo entre vistas*</th></tr>{rows}</table>
<p>*Mediana de la diferencia absoluta entre logaritmos de distancias, multiplicada por 100;
no es un error frente a medidas reales. Zonas y consenso cubren las mismas direcciones.</p>
<p>Las posiciones trasladadas son vistas de una geometría estimada, no nuevas observaciones del lugar.
La resolución común es 256×256 direcciones, con puntos de cuatro píxeles al renderizar.
Los bordes con saltos de profundidad se filtran igual en las tres variantes.
Las distancias originales ya tenían ajustes por vista y por cuadro; esta prueba los hereda.
No hay calibración métrica ni validación del cuerpo de los jugadores. Los tiempos son los pedidos
al decodificador en la prueba anterior; sus marcas PTS reales todavía no fueron verificadas.</p>
<p>CPU: {metrics['elapsed_seconds']:.2f} s en el motor de combinación y renderizado;
no incluye la inferencia previa de MoGe2. Esta corrida no usó GPU ni volvió a ejecutar el modelo.</p>
<p>Estado: videos generados y decodificados completos; calidad visual pendiente de tu revisión.
Informe autónomo sin conexiones externas. SPEC: FE-003-optical-sweep-comparison.</p>
<pre>{html.escape(json.dumps(manifest, ensure_ascii=False, indent=2))}</pre></details></html>'''
    with (output / 'cancha3d-938-942-barrido.html').open('x', encoding='utf-8') as stream:
        stream.write(document)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--lens', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--engine', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    required_tmp = Path.home() / 'home.codex/tmp'
    for key in ('TMPDIR', 'TMP', 'TEMP'):
        if Path(os.environ.get(key, '')) != required_tmp:
            raise ValueError(f'{key} must point to {required_tmp}')
    if not args.scratch.resolve().is_relative_to(required_tmp.resolve()):
        raise ValueError('Scratch must be within the authorized temporary root')
    args.scratch.mkdir(parents=True, exist_ok=False)
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    sources = pack(args.source, args.lens, args.scratch / 'input.bin')
    subprocess.run([str(args.engine), str(args.scratch / 'input.bin'), str(args.scratch / 'render')],
                   check=True, timeout=300)
    metrics = json.loads((args.scratch / 'render/metrics.json').read_text())
    videos = []
    for name in ('optical', 'inspection'):
        videos.append(encode(args.scratch / f'render/{name}.rgb', args.output / f'{name}.mp4',
                             args.output / f'{name}.png'))
    manifest = {'schema': 'optical-sweep/1', 'sources': sources, 'videos': videos,
                'engine_sha256': digest(args.engine), 'input_block_sha256': digest(args.scratch / 'input.bin'),
                'rust_source_sha256': digest(Path(__file__).with_name('ray_sweep_engine.rs')),
                'adapter_sha256': digest(Path(__file__)), 'elapsed_seconds': time.monotonic() - start,
                'engine_io': (args.scratch / 'render/engine-io.txt').read_text(),
                'scope': 'CPU reuse of eight saved MoGe2 outputs; no new inference; manual visual review pending'}
    for item in sources:
        if digest(Path(item['path'])) != item['sha256']:
            raise RuntimeError('Source changed during comparison')
    for name, value in (('metrics.json', metrics), ('manifest.json', manifest)):
        with (args.output / name).open('x') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
    report(args.source, args.output, metrics, manifest)
    print(json.dumps({'output': str(args.output), 'elapsed_seconds': time.monotonic() - start,
                      'coverage_first_frame': metrics['frame_metrics'][0]}, indent=2))


if __name__ == '__main__':
    main()
