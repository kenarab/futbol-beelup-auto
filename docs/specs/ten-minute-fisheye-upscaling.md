# Ten-minute wide-view fisheye and x2plus benchmark

Status: stopped and superseded by the owner's geometry rejection and one-hour
budget,2026-10-25. See fisheye-validation-and-queued-comparison.md. The original
long output was not completed; preserved partial chunks are not an accepted
corrected match. All future GPU work requires Nexo queue integration.
Historical authority: U12 in the source
register. The owner explicitly requests this after the short comparison and
selects x2plus. Coordinator review: separate nominal wall-clock labels, media
timestamps, speculative kickoff and actual model/runtime evidence.

## Input and output

Use the earliest dated complete corpus match, 35379808 (2026-09-14). The page
labels 20:00, but the first original URL covers 20:05–20:10. Locate the original
whose URL begins 20:20 and sum preceding container durations to locate its start
in match.mp4 (expected 900.48 seconds). Render exactly 600 media seconds from
that offset at 25 FPS. Record the original URL/time labels, source and archive
metadata hashes, summed offset and the small container-versus-clock discrepancy;
the nominal request is 20:20–20:30, not recording minutes 20–30.

Correct the full wide viewing frame using the short pilot's provisional
rotate/v360 cylindrical settings (170°/100°, yaw0°, pitch25°, rotation−15°),
1024×576, then native x2plus to 2048×1152. Preserve original media and audio.
No crop following, changed calibration or automatic event claims in this render.

## Hardware and execution bounds

- First verify CUDA decoding and H.264 NVENC encoding on a bounded two-second
  clip, with actual execution rather than encoder-list availability alone.
- FFmpeg 8.0.1 on this host has CPU v360 but no v360 CUDA/Vulkan filter. Run
  geometry on CPU with two threads; use GPU decoding, selected x2plus CUDA0
  inference and NVENC encoding where the hardware test succeeds. Record host
  transfers and CPU color conversion. No new GPU projection implementation.
- Benchmark at most three native-size frames with untiled FP16 x2plus to assess
  VRAM and speed. This is an explicit configuration trial, not a silent change
  after OOM. Stop on OOM/non-finite output; do not automatically choose another
  model, device or precision. If successful, reuse that configuration for the
  long run. Record that it differs from the earlier tiled benchmark.
- One GPU worker, CUDA0, batch1, existing GPU lock and Nexo RAM admission/limits;
  start with an estimated 1.4 GiB host RAM, separate from VRAM. No limit increases.
  That conservative admission was rejected before inference. A separately
  admitted CPU-only load measured 779,380 KiB peak Python RSS (about 0.743 GiB),
  with CUDA uninitialized. Revised three-frame preflight estimate: 0.95 GiB host
  RAM, allowing about 0.2 GiB above that load peak before the launcher's 30%
  margin and hard bound. Measure the actual GPU preflight before admitting the
  long run; do not lower estimates further merely to force admission.
- Long input bound: 600 media seconds, 15,000 normalized frames; 8-hour outer
  and internal deadline. Stop on decoder/encoder/model errors. Save progress
  atomically at least every 25 frames with processed source time, elapsed time,
  measured rate, estimated remaining time and allocator peak memory. Estimates
  are provisional, never a deadline promise.
- Run in a dedicated user service/scope through the existing quota launcher,
  independent of the interactive turn. Retain bounded logs, exact argv/env,
  source/spec/worker/weight hashes and checkpoints. No other GPU inference starts
  while it runs. This is one authorized ten-minute render, not the full match.

## Artifacts and acceptance

Reserve a new external output folder with status/progress JSON, hardware preflight
report, representative frames, and independently finalized short MP4 chunks plus
a final concatenated MP4 when complete. Keep scratch/cache/logs only under the
mandated temporary root. Never mark partial video as complete. Final acceptance:
15,000 frames at 25 FPS, 2048×1152, preserved audio range, complete decode and
source/weight hashes unchanged. Record failure/timeout explicitly if it occurs.
Benchmark output includes actual runtime, throughput and CUDA allocator peaks;
device-wide sampled usage and cgroup RAM have distinct meanings.

The large ten-minute file is not automatically added to Nexo's 8 MiB media
allowlist. The existing short comparison remains available for visual review.
No server size-limit change or general streaming implementation belongs here.

## Kickoff follow-up

The owner reports play usually starts around 20:10–20:15. Treat this as a search
hint, not a label. A later bounded kickoff pilot must distinguish previous-match
play, warm-up and target sustained play against manually reviewed temporal
examples, preserving unknown intervals. This render does not determine kickoff,
the final score or owner identity. Training on conventional broadcast images
does not establish that an arbitrary corrected view improves detector accuracy.

Verification: actual hardware codec probe, bounded native-size model benchmark,
offline timeline/progress contract checks, one guarded long launch, observed
progress and recorded unit/limits. Final probe/decode checks execute in the
worker when it finishes; do not claim completion from launch alone.
