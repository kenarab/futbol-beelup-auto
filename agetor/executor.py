#!/usr/bin/env python3
"""Run established project checks without a model call."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

COMMANDS = {
    'tests': [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
    'doctor': [sys.executable, '-m', 'futbol_beelup', 'doctor', '--json'],
    'adapter-tests': [sys.executable, 'agetor/test_setup.py'],
    'export-tests': [sys.executable, 'agetor/test_export_methodology.py'],
    'pipeline-tests': ['bun', 'agetor/test_pipelines.ts'],
    'diff-check': ['git', 'diff', '--check'],
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=COMMANDS)
    parser.add_argument('--workdir', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    workdir = args.workdir.resolve()
    environment = os.environ.copy()
    environment['PYTHONPATH'] = str(workdir / 'src')
    return subprocess.run(COMMANDS[args.check], cwd=workdir, env=environment, check=False).returncode

if __name__ == '__main__':
    sys.exit(main())
