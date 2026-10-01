#!/usr/bin/env python3
"""Export committed methodology files with provenance; exclude runtime state."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PREFIXES = ('.agents/', 'agetor/', 'docs/')
CONTEXT = {'AGENTS.md', 'MULTIAGENT_ROLES.md', 'README.md', 'ROADMAP.md', 'pyproject.toml'}


def export(destination, root=ROOT):
    destination = destination.resolve()
    if destination.exists():
        raise ValueError('Destination exists; choose a new directory.')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    tracked = subprocess.check_output(['git', 'ls-tree', '-r', '-z', revision], cwd=root)
    modes = {}
    for entry in tracked.split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.decode().split('\t', 1)
        if name.startswith(PREFIXES) or name in CONTEXT:
            mode = metadata.split()[0]
            if mode not in ('100644', '100755'):
                raise ValueError('Unsupported non-regular template file: ' + name)
            modes[name] = mode
    paths = sorted(modes)
    if not paths:
        raise ValueError('No committed methodology files found.')
    destination.mkdir(parents=True)
    hashes = {}
    for name in paths:
        content = subprocess.check_output(['git', 'show', revision + ':' + name], cwd=root)
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)
        output.chmod(int(modes[name], 8) & 0o777)
        hashes[name] = hashlib.sha256(content).hexdigest()
    manifest = {'schema_version': 1, 'source_commit': revision,
                'scope': 'Committed methodology template; excludes full application source and Git history.',
                'files': hashes, 'git_file_modes': modes}
    (destination / 'bundle-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (destination / 'START_HERE.md').write_text(
        '# Agent methodology template\n\n'
        'Start with [the methodology guide](agetor/methodology/README.md) and '
        '[porting checklist](agetor/methodology/PORTING.md).\n\n'
        'Adapt project-specific roles, checks, paths, and unique profile/pipeline names '
        'before applying to a new project. This is not a complete application checkout.\n'
    )
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        result = export(args.destination)
        print(json.dumps({'destination': str(args.destination.resolve()),
                          'source_commit': result['source_commit'], 'files': len(result['files'])}, indent=2))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
