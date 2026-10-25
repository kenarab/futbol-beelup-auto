# Local upscaling pilot — 2026-10-25

Authority: U6/U7, SR6/SP6 in `docs/SPECIFICATIONS.md`; contract: UP-001 after Astra
and Fable reviews. Input spec commit `78ab047`; exact UP-001 SHA-256 at launch:
`4c9b602d163947fc504f2c6a7f775f38c34e9749ca483e46359e307846807471`.
The experimental worker was untracked at launch, SHA-256:
`102a2815d0710dff45d911d25ce9aa43f14429f7b16ba5db44dc2107cb8d2be5`.
The final implementation commit contains that same worker; the export folder
retains a copy. Specs preceded implementation, and unrelated archive work stayed
outside this change's staging.

## Input, scope and geometry

Source: archived match 36058628, recording interval [1800, 1802) seconds.
Original SHA-256 (checked before and after, unchanged):
`b1995b9c03e7924b0d678469b4ee1257ea0b024b4b1705dc02e7c5efadaa6418`.
A source frame at 1800 seconds was inspected and showed usable player/field
detail. Exact previous fisheye tuning was unavailable; this first comparison
preserves the original 1024×1024 fisheye geometry. It does not reproduce or
replace the user's earlier dewarping trial.

The source timestamps are irregular, including 1800.759 → 1800.960 seconds.
The common lossless FFV1 sample explicitly normalizes to 25 FPS, producing
49 decoded frames/1.96 seconds. Source PTS, stream/time-base metadata and the
normalization policy remain in `run.json`; repeated/omitted frames from this
normalization must not be attributed to a model. The input audio was encoded
once to AAC and stream-copied into all three outputs. All variants used identical
decoded input hashes and encoded-audio payload hashes.

Export dimensions: 2048×2048. Encoding: libx264, CRF 18, fast, yuv420p; explicit
full RGB to limited BT.709 YUV conversion and tags. Source color metadata is
recorded; a common BT.709 assumption is used when absent, not claimed as a
calibrated recovery of the camera's color pipeline. Comparison PNGs come from
the pre-encode arrays at identical frame IDs and source-coordinate rectangles.

## Model files and local environment

| Model | Official release | Bytes | Local SHA-256 |
| --- | --- | ---: | --- |
| realesr-general-x4v3 | v0.2.5.0 | 4,885,111 | 8dc7edb9ac80ccdc30c3a5dca6616509367f05fbc184ad95b731f05bece96292 |
| RealESRGAN_x2plus | v0.2.1 | 67,061,725 | 49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb |

Total weights: 71,946,836 bytes (0.07195 decimal GB), excluding runtime packages,
caches and exports. Files live under `$FUTBOL_DATA_DIR/models/upscale` and were
downloaded separately from inference. General uses its single checkpoint at
denoise strength 1.0, native 4× followed by Lanczos4 downsampling to 2×. x2plus
is native 2×. No wdn weights, face restoration or automatic downloads were used.

Device: NVIDIA GeForce RTX 3060, CUDA device 0, 12,288 MiB. The current PyTorch
CUDA device-properties call reported `total_memory=12,487,819,264` bytes;
the NVIDIA-SMI hardware total and this API value should not be conflated.
Installed project stack: torch 2.11.0+cu128, torchvision 0.26.0+cu128,
opencv-python 4.14.0.94. Isolated additions: spandrel 0.4.2, safetensors 0.8.0,
einops 0.8.2, loaded through a target directory under the temporary root.
Project/system dependencies were not replaced. Exact wheel hashes are retained
in the exported `preparation.json`.

Both model runs used FP16, batch 1, 256×256 source-pixel cores and clipped
32-pixel source context; scaled context was discarded before native-scale CPU
assembly. At most one frame's tiles occupied the GPU; full native output was
bounded to 4096×4096 pixels on CPU. A nonblocking GPU-0 file lock serialized this
worker; no other AI agent or inference process was launched by it.

## Measured results

| Variant | Frames | Variant wall seconds | Processing seconds/frame | Peak CUDA allocated bytes | Peak CUDA reserved bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lanczos4 | 49 | 4.36 | 0.0242 | n/a | n/a |
| general-x4v3 | 49 | 46.16 | 0.8666 | 56,544,256 | 106,954,752 |
| x2plus | 49 | 79.38 | 1.5389 | 244,577,280 | 572,522,496 |

Total worker wall time: 137.65 seconds. FFV1 sample preparation: 0.61 seconds.
Variant wall time includes model loading/transfer, processing and encoding
finalization. Processing time includes tiling, transfers, model execution,
CPU assembly and final resizing. Pipe-write blocking time is separately recorded;
encoding overlaps processing, so it is not an independent additive benchmark.
Recorded CUDA-event kernel totals: 17.52 s general, 72.21 s x2plus.

Memory figures are PyTorch allocator statistics for this tiled worker, including
resident weights; they are not total-device peak VRAM, CPU memory or a guarantee
for untiled/full-resolution inference. No full-match throughput claim is made.

## Verification and limits

- Offline command: `.venv/bin/python -B -m unittest discover -s experiments -p
  'test_upscale_pilot.py' -v`: two tests passed, exit 0. The non-divisible
  context-dependent fixture matches whole-frame results at both native scales;
  coordinate mismatch, output-size and deadline guards are exercised.
- The bounded command in `experiments/README.md` ran once after those checks,
  with aggregate inference deadline 600 s and external timeout 900 s, exit 0.
  No OOM, retry, silent model/device substitution or full-match job occurred.
- All three exports passed ffprobe frame/dimension/duration checks and full
  short video/audio FFmpeg decode (exit 0). Identical sequence hash:
  `fcd47b85385541fdab8c0903e52ec35beef64cc83a90473003ccb789bd198629`.
  Identical encoded-audio payload SHA-256:
  `7a9361989d1c4390ffd0ebb08e0fe74e845c301c6be783af3be4777d811f11ce`.
- Static comparison inspected at normalized frame 24, source-pixel crop
  [620,270,876,526]. The compact model strongly smooths clothes/background and
  looks synthetic; x2plus remains visually closer to the Lanczos baseline.
  This is a subjective static observation, not recovered-detail accuracy.
- Temporal shimmer and usefulness require playback review. There is no
  high-resolution ground truth and no demonstrated gain in ball detection,
  identity, score extraction or highlight quality. UP-001 is implemented with
  structural/static evidence, not fully validated for match-wide use.
- Documentation whitespace check: `git diff --check`, exit 0. No unchanged
  application tests, archive downloads or analysis models were rerun.

Final artifacts:
`/home/alephbet/home.codex/data/futbol-data/outputs/upscale-pilot-20261025-36058628/`:
`lanczos.mp4`, `general.mp4`, `x2plus.mp4`, pre-encode PNGs, `comparison.png`,
`run.json`, `preparation.json`, `executed-worker.py`.
The coordinator linked unchanged preparation metadata and the exact worker after
the successful process; this provenance step repeated no inference. All staging,
isolated packages, caches, extracted samples and transient logs remain under
`~/home.codex/tmp/upscale-pilot-20261025`, with TMPDIR/TMP/TEMP and library-cache
variables explicitly set there. Source media, credentials, weights and exports
are outside Git. Full-match processing and alternate denoise trials remain out
of scope.
