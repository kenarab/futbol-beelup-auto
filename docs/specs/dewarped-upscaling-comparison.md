# Dewarped wide and local-view upscaling comparison

Status: pilot complete and HTTP-published; owner playback review pending,
2026-10-25. Authority: U11 in
`docs/SPECIFICATIONS.md`. Coordinator review: preserve separate analysis/viewing
geometry and label provisional calibration and fixed framing explicitly.

## Requested behavior and decision

The owner selects `RealESRGAN_x2plus.pth` and wants comparison after fisheye
correction. Evaluate a wide corrected view and a narrower perspective view of
the same source interval. Keep the original source. The prior visually accepted
dewarp settings have not been located; do not claim to reproduce them.

Proposed viewing pipeline: select a camera direction/FOV from reviewed source
observations, directly reproject the original fisheye to that view, then apply
x2plus at final export. Keep a wide context view for analysis/recovery. A virtual
camera needs the original lens geometry even if only a local view is rendered;
cropping raw fisheye and assuming a newly centered lens is invalid. Avoid an
unnecessary full-resolution, full-match corrected/upscaled intermediate.

## Pilot bounds and variants

- Reuse match 36058628, source interval [1800,1802), at most 60 normalized frames
  at 25 FPS. Record original PTS, source hash/time base and explicit CFR mapping.
- Extract one source frame and at most six CPU projection previews to choose
  provisional framing. Start from existing dewarp defaults: input FOV 180°,
  source rotation -15°, wide cylindrical FOV 170°/100°, yaw 0°, pitch 25°.
  Record all final filters; no calibrated lens accuracy is claimed.
- Wide view: 1024×576 before 2× export. Local perspective: 640×360, horizontal
  FOV 90° with aspect-consistent vertical FOV, fixed direction chosen from the
  previews. Its location is manual framing, not validated automatic ball tracking.
- For each geometry compare Lanczos4 and native x2plus at identical dimensions,
  input decoded hashes, normalized frame count and audio. Geometry differs
  between wide/local views: their quality/runtime is not a like-for-like model
  accuracy benchmark. Only within-geometry comparisons isolate upscaling.
- One GPU worker, CUDA0, batch 1, FP16 if supported, source tiles 256 with
  32-pixel context; reuse tested `upscale_pilot.tiled`. No new weights, detectors,
  training, automatic camera following or full-match processing. Aggregate
  inference deadline 600 seconds, outer timeout 900 seconds. Use Nexo's existing
  project memory admission/limits without increasing them; stop on failure.
- Stream frames from task-local lossless intermediates; at most one frame's
  tiles on GPU. All scratch/cache/logs under `~/home.codex/tmp`. Reserve a new
  output directory under the configured data root and never overwrite a pilot.

CPU preview decision: inspect five projection previews from source time 1800.
Keep yaw 0°/pitch 25° for both views; local vertical FOV is approximately 58.72°.
The local view covers central players and deliberately omits some wide context;
it is not asserted to be centered on a verified ball. Preliminary RAM estimate:
1.2 GiB before the launcher's existing 30% margin; actual cgroup memory and CUDA
allocator peaks are separate evidence. No limits are raised.

## Acceptance and evidence

Four playable MP4s plus aligned still comparisons and a static comparison HTML
page. All files retain frame/time/geometry provenance. Common audio is encoded
once and stream-copied. Use the original pilot's BT.709 assumption and matching
libx264 CRF18/yuv420p encoding. Verify frame counts, sizes, video duration within
one frame, identical encoded audio and full short-clip decode. Preserve source
and weight hashes; record runtime, allocator memory, exact worker/spec hashes
and software/filter versions. No source-detail, tracking or event-accuracy gain
may be inferred from visual sharpness.

Publish the new comparison group through the already authorized Nexo media
viewer, registering only named generated artifacts with hashes. Preserve the
old comparison, authentication and service behavior. Check authenticated files,
MP4 byte ranges and hashes after a scoped viewer reload. Owner playback/quality
acceptance remains a separate pending step.

Verification: existing meaningful tiling tests; bounded CPU previews; one
quota-guarded worker run; its probe/decode/hash contracts; visual still inspection;
registered-media tests and actual LAN delivery checks; staged whitespace checks.
No unchanged full application test suite or new model reviewer is required for
this experiment-only slice. Dynamic lens-aware following remains future work.
