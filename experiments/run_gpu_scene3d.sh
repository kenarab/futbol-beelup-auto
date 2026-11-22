#!/usr/bin/env bash
# Fixed, reviewed launcher. Nexo supplies the registered clean checkout as cwd.
set -euo pipefail
export TMPDIR=/home/alephbet/home.codex/tmp TMP=/home/alephbet/home.codex/tmp TEMP=/home/alephbet/home.codex/tmp
export PYTHONDONTWRITEBYTECODE=1
export TORCH_HOME=/home/alephbet/home.codex/tmp/gpu-scene3d-20261122/torch
export HF_HOME=/home/alephbet/home.codex/tmp/gpu-scene3d-20261122/hf
export MPLCONFIGDIR=/home/alephbet/home.codex/tmp/gpu-scene3d-20261122/mpl
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec .venv/bin/python -B experiments/gpu_scene3d_worker.py "$@"
