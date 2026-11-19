# Bounded local experiments

Current owner instruction,2026-10-25: the provisional fisheye geometry was
rejected and its long render stopped. All future GPU execution must use Nexo's
dispatcher after approved geometry/profile/activation. Direct CUDA/systemd
commands below are historical evidence, not current launch instructions. See
[replacement spec](../docs/specs/fisheye-validation-and-queued-comparison.md)
and the unsubmitted proposal in docs/gpu-queue/football-comparison-proposal.json.

`fisheye_line_fit.py` is CPU-only. It fits one focal parameter from reviewed
points on one painted straight line; it does not validate a physical lens.
The offline known-geometry tests and measured limitations are recorded in the
[line-fit audit](../docs/audits/2026-10-25-fisheye-line-fit.md).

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

`ten_minute_upscale.py` implements the explicitly requested
[ten-minute benchmark](../docs/specs/ten-minute-fisheye-upscaling.md). It is
hard-bounded to the earliest match's nominal 20:20–20:30 interval, parsed from
original URL start labels and accumulated container durations. Run `benchmark`
first (three full-frame FP16 samples), then `render` with the same four explicit
path arguments. Rendering refuses a changed source/weight/worker/spec identity.
Both stages require the existing Nexo memory admission wrapper and CUDA0 lock.

The measured run uses GPU NVDEC/x2plus/NVENC and CPU FFmpeg v360. A user service
keeps the render independent of the interactive turn, with an eight-hour timeout.
Every25 frames it atomically writes external `progress.json`; every250 frames it
finalizes an independently decodable ten-second chunk. Those checkpoints and
task logs survive a failure; this worker does not automatically resume or retry.
Complete status requires final mux,15000-frame/duration and full decode checks.
The large export is not registered in Nexo's short-media allowlist. See the
[preflight/launch audit](../docs/audits/2026-10-25-ten-minute-upscaling.md).

Offline timeline regression checks:

```sh
.venv/bin/python -B -m unittest discover -s experiments -p 'test_ten_minute_upscale.py' -v
```

FE-003 exploratory 3D probe (MoGe2 over five same-center rotations) and its local,
self-contained viewer (open the HTML from disk; no server, no network):

```sh
.venv/bin/python -I -W ignore experiments/scene3d_probe.py --video "$FUTBOL_DATA_DIR/matches/37434351/match.mp4" \
  --times 938 --views 5 --lens experiments/configs/lens-cancha3.json --weights <model.pt> --tag vitl \
  --moge-src <MoGe@925b8ed> --packages <isolated utils3d target> --out "$FUTBOL_DATA_DIR/outputs/scene3d-37434351"
.venv/bin/python -I experiments/scene3d_page.py --run-dir "$FUTBOL_DATA_DIR/outputs/scene3d-37434351" --times 938 \
  --match 37434351 --vendor <three r128 dir> --output "$FUTBOL_DATA_DIR/outputs/scene3d-37434351/cancha3d-938.html"
.venv/bin/python -B -m unittest experiments/test_scene3d_probe.py -v
```
