# Bounded local experiments

`upscale_pilot.py` implements [UP-001](../docs/specs/UP-001-local-upscaling.md).
It is an experiment worker, not a new production CLI. Base application/GPU
dependencies remain unchanged. Never run it on a full match by extending its
hard bounds without a new spec slice.

The measured pilot used the project Python environment plus isolated target
packages: spandrel 0.4.2, safetensors 0.8.0 and einops 0.8.2. Download/install those
into a fresh task folder under `~/home.codex/tmp`; retain wheel hashes. Do not
install them into system Python or overwrite the project environment.

Supply the explicitly downloaded official `realesr-general-x4v3.pth` and
`RealESRGAN_x2plus.pth` under the configured data root's `models/upscale/`.
The worker performs no model download, denoise interpolation, GPU fallback or
training. Native-scale assembly is on CPU; only context tiles are on CUDA.

From the repository, source the ignored `.env` and set `TMPDIR`, `TMP` and `TEMP`
to `~/home.codex/tmp`. Also put npm, XDG, Hugging Face and Torch caches under that
temporary root. Use a new scratch/output directory for every execution; the
example scratch and output below already exist and must not be overwritten.

Measured command (with the isolated package folder in `PYTHONPATH`):

```sh
PYTHONPATH="$TMPDIR/upscale-pilot-20261025/packages:src" \
timeout --signal=TERM --kill-after=10s 900s \
.venv/bin/python -B -u experiments/upscale_pilot.py \
  --source "$FUTBOL_DATA_DIR/matches/36058628/match.mp4" \
  --weights "$FUTBOL_DATA_DIR/models/upscale" \
  --output "$FUTBOL_DATA_DIR/outputs/upscale-pilot-20261025-36058628" \
  --scratch "$TMPDIR/upscale-pilot-20261025" \
  --start 1800 --device cuda:0
```

Run the offline boundary/resource checks with:

```sh
.venv/bin/python -B -m unittest discover -s experiments -p 'test_upscale_pilot.py' -v
```

The tests use a small non-divisible synthetic frame and a context-dependent
filter, comparing tiled output against whole-frame output at 2× and 4×. They
also cover native-coordinate mismatches, the output-size guard and deadline.
No GPU/model downloads are needed. The installed optional NumPy/OpenCV stack is
required for these checks; absence is an explicit skip.

Outputs: three equal-size MP4s, pre-encode PNGs, `comparison.png` and `run.json`.
For the recorded experiment, `preparation.json` links official asset URLs, weight
hashes and wheel hashes; `executed-worker.py` preserves the exact measured worker.
Those artifacts and source hashes establish reproducibility/provenance, not a
high-resolution ground truth. Inspect video playback before accepting temporal
quality. See [measured evidence](../docs/audits/2026-10-25-upscaling-pilot.md).

`football_detection_pilot.py` implements the separate
[football detector pilot](../docs/specs/football-event-pilot.md). It samples
source seconds 1800–1810 at 8 FPS, running the explicitly local player and ball
checkpoints sequentially on CUDA0. The measured launch used Nexo's existing
memory-quota wrapper, a 900-second outer timeout and task-local caches; the exact
command and observed limitations are in the
[detector audit](../docs/audits/2026-10-25-football-detectors.md).
It produces annotated clips and object observations, not recognized goals,
dribbles or confirmed player identities. Further inference awaits owner review
of the existing upscaling comparison.

`dewarp_upscale_pilot.py` runs the separate
[dewarped comparison](../docs/specs/dewarped-upscaling-comparison.md), with two
fixed projections and Lanczos/x2plus pairs on the same two source seconds.
Run through the existing Nexo memory launcher with the same isolated Spandrel
packages and task-local caches. Required arguments are `--source`, `--weights`,
`--output` and `--scratch`. Measured results and the web comparison are in its
[audit](../docs/audits/2026-10-25-dewarped-upscaling.md). It does not track the ball.
