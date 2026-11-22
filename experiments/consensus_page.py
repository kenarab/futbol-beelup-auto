"""Export the Rust consensus cloud as a flat, local interactive viewer bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

import numpy as np

from scene3d_page import VENDOR, vendor_script

RECORD = np.dtype([('xyz', '<f4', (3,)), ('rgb', 'u1', (3,)), ('view', 'u1')])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_clouds(path):
    data = path.read_bytes()
    if len(data) < 92 or data[:8] != b'FSWPC001':
        raise ValueError('Invalid cloud interchange magic/header')
    count = struct.unpack_from('<I', data, 8)[0]
    basis = np.array(struct.unpack_from('<9d', data, 12)).reshape(3, 3)
    reference = struct.unpack_from('<d', data, 84)[0]
    if (count != 8 or not np.isfinite(basis).all() or not np.allclose(basis @ basis.T, np.eye(3), atol=1e-5)
            or not np.isfinite(reference) or reference <= 0):
        raise ValueError('Invalid cloud basis/reference/count')
    frames, offset = [], 92
    for index in range(count):
        if offset + 12 > len(data):
            raise ValueError('Truncated cloud frame header')
        seconds, n = struct.unpack_from('<dI', data, offset)
        offset += 12
        if seconds != 938 + index / 2 or not 0 < n <= 65536 or offset + n * 16 > len(data):
            raise ValueError('Invalid cloud frame time/count/length')
        records = data[offset:offset + n * 16]
        array = np.frombuffer(records, dtype=RECORD)
        if (not np.isfinite(array['xyz']).all() or (np.linalg.norm(array['xyz'], axis=1) <= 0).any()
                or (array['view'] >= 9).any()):
            raise ValueError('Invalid cloud coordinates/view IDs')
        frames.append({'time': seconds, 'n': n, 'records': records})
        offset += n * 16
    if offset != len(data):
        raise ValueError('Trailing cloud interchange data')
    return basis.tolist(), reference, frames


def write_ply(target, frame):
    records = np.frombuffer(frame['records'], dtype=RECORD)
    packed = np.empty(frame['n'], dtype=[('xyz', '<f4', (3,)), ('rgb', 'u1', (3,))])
    packed['xyz'], packed['rgb'] = records['xyz'], records['rgb']
    header = (f'ply\nformat binary_little_endian 1.0\ncomment visible consensus surfaces; source camera x-right y-down z-forward; relative units\n'
              f'element vertex {frame["n"]}\nproperty float x\nproperty float y\nproperty float z\n'
              'property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n')
    with target.open('xb', buffering=1 << 20) as stream:
        stream.write(header.encode('ascii'))
        stream.write(packed.tobytes())


def runtime_estimate(source):
    totals, evidence = [], []
    for i in range(8):
        path = source / f'rot-vitl9-{938+i/2:g}.json'
        data = path.read_bytes()
        info = json.loads(data)
        if info['device'] != 'cpu':
            raise ValueError('Runtime estimate must identify the measured device')
        total = sum(v['infer_s'] for v in info['views'].values())
        totals.append(total)
        evidence.append({'file': str(path), 'sha256': sha(data), 'inference_seconds': total})
    mean = sum(totals) / len(totals)
    return {'measured_device': 'cpu', 'nine_view_seconds_per_source_frame': totals,
            'mean_seconds': mean, 'ten_minutes_at_2fps_hours': mean * 1200 / 3600,
            'ten_minutes_at_1fps_hours': mean * 600 / 3600,
            'limits': 'Linear inference-only extrapolation from eight frames; excludes decode, load, fusion/export; GPU unmeasured',
            'sources': evidence}


def build(cloud, vendor, output, source):
    basis, reference, frames = read_clouds(cloud)
    output.mkdir(parents=True, exist_ok=False)
    config = {'basis_columns': basis, 'reference': reference, 'frames': [],
              'fps_geometry': 2, 'source_interval': [938, 942], 'timing': runtime_estimate(source)}
    for index, frame in enumerate(frames):
        name = f'frame-{index:03d}.bin'
        data = b'PCFRAME1' + struct.pack('<Idd', frame['n'], frame['time'], reference) + frame['records']
        (output / name).write_bytes(data)
        config['frames'].append({'file': name, 'n': frame['n'], 'time': frame['time'],
                                 'bytes': len(data), 'sha256': sha(data)})
    write_ply(output / 'model-938.bin', frames[0])  # browser suggests .ply on download; Nexo binary allowlist
    for name in VENDOR:
        vendor_script(vendor, name)  # exact pinned integrity check; copy unchanged bytes
        shutil.copyfile(vendor / name, output / name)
    template = Path(__file__).with_name('consensus_viewer.js').read_text()
    (output / 'viewer.js').write_text('const CONFIG = ' + json.dumps(config) + ';\n' + template)
    shutil.copyfile(Path(__file__).with_name('consensus_viewer.html'), output / 'index.html')
    mime = {'.html': 'text/html', '.js': 'text/javascript', '.bin': 'application/octet-stream'}
    files = [{'name': p.name, 'mime': mime[p.suffix], 'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
             for p in sorted(output.iterdir())]
    if any(f['bytes'] > 8 << 20 for f in files):
        raise ValueError('Nexo per-file limit exceeded')
    manifest = {'schema': 'futbol-consensus-viewer/1', 'entrypoint': 'index.html', 'files': files,
                'cloud_sha256': sha(cloud.read_bytes()), 'config': config,
                'download_model': {'file': 'model-938.bin', 'suggested_name': 'model-938.ply',
                                   'format': 'binary little-endian PLY, xyz:f32 and RGB:u8, stride15 after ASCII header'},
                'binary_format': {'magic': 'PCFRAME1', 'endianness': 'little', 'header_bytes': 28,
                                  'header': 'magic8,count:u32,requested_seconds:f64,reference_radius:f64',
                                  'stride_bytes': 16, 'record': 'x:f32,y:f32,z:f32,r:u8,g:u8,b:u8,owner_view:u8',
                                  'coordinates': 'source camera x-right,y-down,z-forward; inherited relative model units'},
                'client_limits': {'frames_in_gpu': 1, 'point_buffer_bytes_max': 2 << 20,
                                  'data_ram_target_bytes': 32 << 20,
                                  'excludes': 'browser/Three/WebGL base memory; not measured total process memory'},
                'limitations': 'Eight requested times, actual source PTS unverified; visible-surface point clouds, no closed mesh or hidden-surface completion; visual acceptance pending'}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'output': str(output), 'frames': len(frames), 'vertices': [f['n'] for f in frames],
                      'bytes': sum(f['bytes'] for f in files), 'cpu_10min_hours': config['timing']['ten_minutes_at_2fps_hours']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cloud', 'vendor', 'output', 'source'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    build(args.cloud, args.vendor, args.output, args.source)
