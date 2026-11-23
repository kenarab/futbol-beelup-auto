"""Package the cached Rust tactical timeline as a flat local interactive report."""
import argparse
import json
from pathlib import Path
import shutil
import struct

import numpy as np
from optical_sweep import digest
from scene3d_page import VENDOR, vendor_script


def validate_binary(path):
    data = path.read_bytes()
    if data[:8] != b'TACTOUT1' or len(data) > 8<<20:
        raise ValueError('Invalid tactical binary')
    n = struct.unpack_from('<I', data, 8)[0]
    pitch = struct.unpack_from('<5f', data, 12)
    if n != 1800 or not all(np.isfinite(v) and v > 0 for v in pitch):
        raise ValueError('Incomplete timeline/invalid pitch')
    offset, previous, known, full = 32, -1., 0, 0
    times, sources, observations = [], [], 0
    initial_score, initial_time = -1e9, 450.
    for _ in range(n):
        source, time, count, complete = struct.unpack_from('<ddII', data, offset); offset += 24
        metrics = np.frombuffer(data, '<f4', count=16, offset=offset).reshape(2,8); offset += 64
        if not np.isfinite(metrics).all() or not 900 <= source < 1800 or not previous < time < 900 or count > 64:
            raise ValueError('Invalid time/metrics')
        previous = time; times.append(time); sources.append(source)
        ids, teams = set(), []
        for _ in range(count):
            id_, team, x, y, vx, vy, confidence, certainty = struct.unpack_from('<II6f', data, offset); offset += 32
            if (id_ in ids or team not in (0,1,2) or not np.isfinite([x,y,vx,vy,confidence,certainty]).all()
                    or not 0 <= x <= pitch[0] or not 0 <= y <= pitch[1]):
                raise ValueError('Invalid track record')
            ids.add(id_); teams.append(team)
        if [teams.count(1), teams.count(2)] != list(metrics[:,0]):
            raise ValueError('Metrics/team count mismatch')
        gate = source >= 1080 and teams.count(1) == 5 and teams.count(2) == 5 and teams.count(0) == 0
        if int(gate) != complete:
            raise ValueError('Coverage gate mismatch')
        known += sum(t != 0 for t in teams); full += complete; observations += count
        if source >= 1080:
            score = 10*min(teams.count(1),teams.count(2))-2*(abs(teams.count(1)-5)+abs(teams.count(2)-5)+teams.count(0))-abs(time-450)/900
            if score > initial_score:
                initial_score, initial_time = score, time
    if offset != len(data) or min(np.diff(sources)) <= 0 or max(np.diff(sources)) > .8:
        raise ValueError('Trailing bytes/temporal gap')
    return {'frames': n, 'pitch': pitch, 'known': known, 'observations': observations, 'full_5v5': full,
            'source_first': sources[0], 'source_last': sources[-1], 'time_first': times[0], 'time_last': times[-1],
            'max_source_gap_seconds': float(max(np.diff(sources))), 'initial_time': initial_time}


def build(source, scene, vendor, output, analysis=None):
    preparation = json.loads((source/'preparation.json').read_text())
    info = json.loads(scene.read_text())
    analysis = analysis or source/'engine'
    validation = validate_binary(analysis/'tactics.bin')
    summary = json.loads((analysis/'summary.json').read_text())
    candidates = [json.loads(line) for line in (analysis/'candidates.jsonl').read_text().splitlines() if line.strip()]
    if any(c['source_pts'] < 1080 for c in candidates):
        raise ValueError('Warm-up candidate')
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(analysis/'tactics.bin', output/'tactics.bin')
    for name in VENDOR:
        vendor_script(vendor, name)
        shutil.copyfile(vendor/name, output/name)
    config = {'video': '../futbol-full-match-20261123/match-2015-2030.mp4',
              'binary': {'bytes': (output/'tactics.bin').stat().st_size, 'sha256': digest(output/'tactics.bin')},
              'summary': summary, 'camera': info['camera_world'], 'candidates': candidates,
              'preparation_seconds': preparation['wall_seconds'], 'duration': 900, 'initial_time':validation['initial_time']}
    template = Path(__file__).with_name('tactics_viewer.js')
    (output/'viewer.js').write_text('const CONFIG = '+json.dumps(config)+';\n'+template.read_text())
    shutil.copyfile(Path(__file__).with_name('tactics_viewer.html'), output/'index.html')
    mime = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.bin': 'application/octet-stream'}
    files = [{'name': path.name, 'mime': mime[path.suffix], 'bytes': path.stat().st_size, 'sha256': digest(path)}
             for path in sorted(output.iterdir())]
    if any(row['bytes'] > 8<<20 for row in files):
        raise ValueError('Nexo per-file limit')
    manifest = {'title': 'Jugada, vista vertical y escena3D · equipos y formación provisionales', 'group': 'Fútbol',
                'entrypoint': 'index.html', 'files': files,
                'interactive': {'scripts': ['three.min.js','OrbitControls.js','viewer.js'], 'binaries': ['tactics.bin']},
                'binary_format': {'magic':'TACTOUT1', 'endianness':'little', 'header':'8magic,u32frames,5f32pitch(L,W,goalCenter,goalWidth,goalHeight)',
                                  'frame':'f64sourcePTS,f64presentationSeconds,u32count,u32complete5v5,16f32metrics',
                                  'player_stride':32, 'player':'u32track,u32team(0unknown/1white/2dark),6f32(x,y,vx,vy,confidence,teamEvidence)',
                                  'metrics':'two teams of8f32:count,centerX,centerY,length,width,hullArea,meanNearestOpponent,unblockedLinks',
                                  'coordinates':'approximate pitch meters, x long axis,y short axis,z=0 at feet; generic avatar height assumed'},
                'validation': validation, 'preparation_sha256': digest(source/'preparation.json'),
                'analysis_summary_sha256': digest(analysis/'summary.json'),
                'analysis_source_sha256': digest(Path(__file__).with_name('ray_tactics.rs')),
                'analysis_team_thresholds': 'white_fraction>0.75; dark_fraction>0.25 and white_fraction<0.4; aggregate per track, unknown otherwise',
                'client_limits': {'frames_in_gpu':1, 'max_player_mesh_groups':64, 'data_ram_target_bytes':32<<20,
                                  'excludes':'browser/Three base RAM; generic shared mesh buffers; no measured total client-process guarantee'},
                'existing_movie': {'url': config['video'], 'sha256': preparation['source_movie_sha256'],
                                   'reuse':'same-origin video element only, not fetch, no duplicate or large_files entry'},
                'limitations': 'Approximate feet/fragmented tracks/provisional teams; schematic bodies not recovered anatomy; no ball/possession/success prediction; acceptance pending'}
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'bundle':str(output), 'manifest_sha256':digest(output/'manifest.json'),
                      'files':len(files), 'bytes':sum(row['bytes'] for row in files), 'validation':validation}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source','scene','vendor','output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--analysis', type=Path)
    a=p.parse_args(); build(a.source,a.scene,a.vendor,a.output,a.analysis)
