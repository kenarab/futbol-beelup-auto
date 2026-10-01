#!/usr/bin/env python3
"""Use Agetor's CLI against an existing core, without starting a daemon."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def command():
    binary = os.environ.get('AGETOR_BIN') or shutil.which('agetor')
    if binary:
        prefix = [binary]
    else:
        source = Path(os.environ.get('AGETOR_SOURCE', str(Path(__file__).resolve().parents[2] / 'agetor')))
        entry = source / 'src/cli/index.ts'
        bun = os.environ.get('AGETOR_BUN') or shutil.which('bun')
        if not bun or not entry.is_file():
            raise ValueError('Set AGETOR_BIN, or AGETOR_SOURCE and AGETOR_BUN for a source checkout.')
        prefix = [bun, str(entry)]
    data = Path(os.environ.get('AGETOR_DATA_DIR', str(Path.home() / 'home.codex/data/agetor'))).expanduser()
    return prefix + ['--no-daemon', '--data-dir', str(data)]


if __name__ == '__main__':
    try:
        sys.exit(subprocess.run(command() + sys.argv[1:], check=False).returncode)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
