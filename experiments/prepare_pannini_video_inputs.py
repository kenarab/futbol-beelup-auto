"""Extract bounded consecutive source frames, preserving original PTS and hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

TMP = Path.home() / 'home.codex/tmp'
STARTS = (900.48, 1200.64, 1470.64)
COUNT = 50
SOURCE_SHA256 = '294f0c996c916818c66a33a931960ab169a029d6b4d7d726fee57be6190cc27d'


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def parse_pts(log, count):
    values = [float(v) for v in re.findall(r'\[Parsed_showinfo[^\n]* n:\s*\d+[^\n]*pts_time:([0-9.]+)', log)]
    if len(values) < count:
        raise ValueError('Missing source PTS')
    values = values[:count]
    if any(b <= a or b-a > .2 for a, b in zip(values, values[1:])):
        raise ValueError('Non-monotonic or discontinuous source PTS')
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    os.environ.update(TMPDIR=str(TMP), TMP=str(TMP), TEMP=str(TMP))
    actual = digest(args.source)
    # The known archive hash is supplied by preserved evidence, never inferred.
    if actual != SOURCE_SHA256:
        raise ValueError('Source archive hash changed')
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = dict(source=str(args.source.resolve()), source_sha256=actual,
                    source_timing='Original PTS; no duplicated extraction frames',
                    export_fps=25, clips=[])
    for index, start in enumerate(STARTS):
        name = 'clip-%02d' % index
        with tempfile.TemporaryDirectory(dir=TMP, prefix='pannini-video-extract-') as temp:
            pattern = str(Path(temp)/'frame-%03d.png')
            argv = ['ffmpeg', '-hide_banner', '-nostdin', '-n', '-threads', '2',
                    '-filter_threads', '2', '-copyts', '-ss', str(start), '-i', str(args.source),
                    '-map', '0:v:0', '-an', '-vf', 'showinfo', '-frames:v', str(COUNT),
                    '-fps_mode', 'passthrough', '-threads', '2', '-start_number', '0', pattern]
            run = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                 text=True, timeout=60, check=False)
            log = TMP / ('pannini-video-extract-' + name + '.log')
            if log.exists():
                raise ValueError('Extraction log already reserved')
            log.write_text(run.stderr)
            if run.returncode:
                raise RuntimeError('Extraction failed; see ' + str(log))
            pts = parse_pts(run.stderr, COUNT)
            images = sorted(Path(temp).glob('frame-*.png'))
            if len(images) != COUNT:
                raise ValueError('Expected exactly 50 extracted frames')
            dest = args.output/name
            dest.mkdir()
            record = dict(name=name, requested_media_seconds=start,
                          argv=argv, log=str(log), frames=[])
            for i, (image, timestamp) in enumerate(zip(images, pts)):
                target = dest/image.name
                shutil.move(str(image), target)
                record['frames'].append(dict(index=i, path=str(target.resolve()),
                                             source_pts=timestamp, sha256=digest(target)))
            manifest['clips'].append(record)
            print(name + ': 50 frames, PTS ' + str(pts[0]) + ' to ' + str(pts[-1]), flush=True)
    (args.output/'inputs.json').write_text(json.dumps(manifest, indent=2)+'\n')


if __name__ == '__main__':
    main()
