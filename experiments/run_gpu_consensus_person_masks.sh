#!/usr/bin/env bash
set -euo pipefail
export TMPDIR=/home/alephbet/home.codex/tmp TMP=/home/alephbet/home.codex/tmp TEMP=/home/alephbet/home.codex/tmp
export YOLO_CONFIG_DIR=/home/alephbet/home.codex/tmp/football-shadow-20261123/yolo
export MPLCONFIGDIR=/home/alephbet/home.codex/tmp/football-shadow-20261123/mpl
export XDG_CONFIG_HOME=/home/alephbet/home.codex/tmp/football-shadow-20261123/xdg
export YOLO_OFFLINE=true YOLO_AUTOINSTALL=false PYTHONDONTWRITEBYTECODE=1
mkdir -p "$YOLO_CONFIG_DIR/Ultralytics" "$MPLCONFIGDIR" "$XDG_CONFIG_HOME"
exec .venv/bin/python -B experiments/gpu_consensus_person_masks.py "$@"
