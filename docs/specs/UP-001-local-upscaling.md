# UP-001: bounded local upscaling

Status: pilot implemented; structural/static checks passed, temporal quality
review pending, 2026-10-25. Authority: U6 in
`docs/SPECIFICATIONS.md`. Astra reviewed the initial draft; coordinator dispositions
are in `docs/audits/2026-10-25-sdd-review.md`. A subsequent review by
`claude-fable-5-1` is recorded there with coordinator dispositions.
Measured execution: `docs/audits/2026-10-25-upscaling-pilot.md`. This status does
not approve full-match upscaling or claim recovered source detail.

Owner decision, 2026-10-25 (U11/U12): select Real-ESRGAN x2plus for subsequent
viewing experiments. The [dewarped comparison](dewarped-upscaling-comparison.md)
is a separate bounded slice; the explicitly requested
[ten-minute benchmark](ten-minute-fisheye-upscaling.md) follows it. Model selection
does not establish corrected-video quality or improved analysis accuracy.

## Requested behavior

Produce local comparisons of an existing match clip using conventional resizing
and downloaded open-source upscalers on the installed RTX 3060. Show whether
viewing improves, alongside runtime, memory and exact weight sizes. Preserve
originals. Upscaled texture is not evidence for a score or player identity.

## First implementation slice

- Use a single 2-second clip from archived match 36058628, initially at source
  recording time 1800 seconds. Inspect a source frame before committing to that
  interval; if unusable, record the replacement timestamp and reason.
- Reuse the previously reviewed fisheye settings/file if identified. Otherwise
  compare upscalers on the source geometry first; a later dewarped comparison
  must record provisional settings rather than claim to reproduce prior tuning.
- Inspect source PTS/time base and record the selected original frame timestamps.
  Use a contiguous interval satisfying both the duration and frame-count limits.
  Explicitly normalize the pilot to 25 FPS if necessary, recording the filter and
  frame mapping; all variants consume the identical normalized sequence/audio.
- Use the same decoded input, source interval, audio, frame rate and 2× output
  dimensions for Lanczos, `realesr-general-x4v3` (native 4×, resized to 2×),
  and `RealESRGAN_x2plus` (native 2×). Use generic photographic weights, not anime.
- Read local weights explicitly. Downloads are a separate preparation action
  from official pinned release URLs; record byte counts and SHA-256 hashes.
  Proposed combined weight download: 71,946,836 bytes, below 0.1 GB.
  General-model denoising is fixed to the single general checkpoint (strength
  1.0); no wdn checkpoint, interpolation or automatic download is used.
- One CUDA worker on device `cuda:0`, batch 1, FP16 if supported, explicit
  256×256 source-pixel cores with 32 source pixels of context on each side.
  Clip context at image edges; crop scaled context from each native-scale result
  before stitching cores. Assemble native-scale output on CPU, then apply the
  OpenCV Lanczos4 4×→2× resampling. Test a small synthetic non-divisible input
  shape offline, not an oversized real input. Record settings; no silent
  device/model fallback or larger model after a failure.
- Cap the aggregate inference for both models at 10 minutes and input at
  2 seconds/at most 60 frames. The command worker owns cancellation; check the
  shared deadline between tiles and use a 15-minute external process timeout
  covering preparation, loading and encoding. Bound each native-scale assembled
  image to 4096×4096 pixels and one frame on the GPU. OOM/timeout stops the run
  without an automatic retry, model or device change. A failure
  or budget stop leaves an explicit incomplete result, not a successful export.
  Run Lanczos, compact general and x2plus in that order. Record per-variant
  complete/failed status; successful variants remain valid if a later one fails.
- Stream frames; no full-match image extraction. Write intermediates/caches/logs
  only under the mandated temporary root. Reserve a unique final export directory
  under `FUTBOL_DATA_DIR/outputs`; do not overwrite an existing experiment.

## Outputs and acceptance

1. Three separate playable comparisons, audio included where present, with
   identical output dimensions and frame counts. Frame/time quantization must
   be explicit; video/container duration must agree with the normalized input
   within one 25-FPS frame (0.04 seconds). Encode normalized audio once to AAC,
   stream-copy that same track into all variants and compare encoded audio
   payload hashes; record AAC priming rather than treating it as model drift.
   Use libx264 CRF 18/preset fast/yuv420p for all variants, with explicit full RGB
   to limited BT.709 YUV conversion/tags. Source color metadata is recorded;
   an absent source matrix requires an explicitly labeled common assumption.
2. A machine-readable run manifest records exact command, source hash/interval,
   preprocessing, FPS, input/output shapes, model hashes/sizes/URLs, environment,
   elapsed inference/encoding time, CUDA peak allocated/reserved memory and errors.
   Distinguish allocator statistics from total device VRAM.
3. Save equal-size comparison crops and representative frames, recording identical
   frame IDs and source-coordinate crop rectangles across variants. Review small/far
   balls, clothing edges, nets, field lines, tile boundaries and temporal shimmer.
   No high-resolution ground truth exists, so do not claim a fidelity gain from
   sharpness or invented PSNR. Manual review may conclude no useful improvement.
4. Verify all exported video/audio streams, frame counts and duration using
   ffprobe and full short-clip FFmpeg decode. Check originals remain unchanged.
5. Report measured seconds per frame; any full-match extrapolation is an explicitly
   labeled rough estimate, not a throughput or deadline promise.

## Verification contract

Preparation: inspect installed package versions, source probe, official release
asset metadata, source licenses and a source frame. Inference: run the explicit
pilot command once, sequentially per model; no full-match job. Verification:
probe/decode those three clips, inspect comparison frames, and `git diff --check`.
If reusable Python logic is added, add meaningful tests for boundary tiling and
frame/time/output validation; no model downloads in offline tests.

Non-goals: changing match archives, improving analysis accuracy by assumption,
AI-generated player/ball details as ground truth, model training, face restoration,
deployment, temporal video-super-resolution frameworks or a general upscaling CLI.
