# Version 2 central Pannini video pilot

Status: pilot completed and report published; owner visual validation pending, 2026-10-25.
Owner: @agente_coordinador. U21 asks for tests with version 2, the chosen
Pannini viewport then Real-ESRGAN x2plus path. This is a new bounded video pilot,
not authorization to process a complete match or modify camera calibration.

Objective: publish three short moving examples so the owner can compare players,
ball, lines and temporal artifacts. Use the first complete match 35379808,
source 1024x1024, and the same fixed central viewport/model/environment from
the completed still experiment at revision 33a31d6. The owner prefers version 2;
this does not establish objectively superior detail to the faster alternative.

Inputs: extract exactly 50 consecutive source frames near each of media times
900.48, 1200.64 and 1470.64 seconds. Record actual source PTS for every frame,
source archive SHA256, extraction argv, selected PNG hashes and input manifest.
No synthetic interpolation or frame duplication on extraction. Source is VFR;
exports are 50 frames at 25 fps (2 seconds), with original PTS mapping retained.
Wall-clock labels are approximate recording labels, not verified kickoff times.
Preserve originals and all earlier outputs; staging/logs under ~/home.codex/tmp.

Version 2: same global 1280x720 Pannini grid, ROI x320/y140/w640/h360, lens
f363/center512 and gravity basis, core256/context32. Compute inverse maps on CPU;
resample tile support using CUDA FP32 bicubic grid_sample align_corners=False;
x2plus native2x FP16 CUDA0 on six globally anchored tiles per frame. Output is
1280x720 with fixed framing, no automatic ball tracking. Weights/environment
reference reused unchanged from the still pilot, with explicit hash checks.

Reference: the same native Pannini ROI, enlarged with OpenCV Lanczos to1280x720,
no neural enhancement. Produce six silent H.264 yuv420p CRF16 videos using CPU
libx264, two threads, faststart, 25fps. Reading, maps, assembly and encoding use
CPU; projection and neural inference use GPU. Do not test a new GPU codec here.
Encoding is lossy: report that browser comparisons are viewing exports; retained
first/last lossless PNGs support checking source results. MP4 files must stay
below the existing 8MiB per-file viewer limit; no viewer limit change is implied.

Bounds: one official Nexo request, maximum300 seconds including teardown grace
(profile290 seconds plus10 dispatcher kill grace; worker internal280 seconds).
At most150 frames, batch1, RAM1.5GiB, VRAM3072MiB, scratch0.5GiB, outputs0.5GiB.
No retry/fallback/download/direct GPU execution. Require Nexo-approved profile,
exact clean tracked HEAD and request-specific outputs. Atomic progress records
frame count, source PTS and partial status. SIGTERM/deadline must stop encoding
and retain failed/cancelled evidence; an incomplete MP4 is never marked complete.

Acceptance: CPU regression tests for exact bounded frame/PTS input selection,
video frame count/rate/shape and interrupted output handling; unchanged geometry
and tiling evidence reused. Independent authorized Astra review before Nexo
registration. Actual queue/worker durations, per-frame pipeline and export times,
peak RSS/CUDA allocator memory, output hashes and ffprobe validation recorded.
Review first/last images and moving examples; do not claim event accuracy or
measured flicker improvement from unaligned pixel differences.

Publication: new dated Fútbol report grouped in the existing Nexo viewer, with
three matched source intervals, version 2/reference videos and lossless details.
Keep previous report links and pending owner visual acceptance. Review registry,
coordinate one project-files reload, verify authenticated HTTPS hashes/routes.
Only media registry/report content changes in Nexo; no dispatcher/server changes.

Sources: U21 is the new project requirement. Existing U19/U20 and primary
OpenCV/Real-ESRGAN/Hugin/PyTorch references and their compatibility caveats remain
mapped in docs/specs/pannini-roi-upscale-order.md and docs/SPECIFICATIONS.md.
The duration, frame count and CPU H.264 export are local design decisions.
Existing implementation/runtime evidence is the prior still result audit; it
does not prove video stability. No new libraries or network downloads needed.

Approved verification: project .venv/bin/python -B -m unittest discover -s
experiments -p test_pannini_roi_video.py -v; CPU-only --check for new worker;
git diff --check; actual single queued run; bounded ffprobe/hash checks on six
finished MP4s; Nexo delivery verification. Broader unchanged suites not required.

Preparation review: four CPU regressions pass after replacing blocking encoder
writes with guarded nonblocking select/os.write. Distinct Codex gpt-6-astra
review found no remaining blockers; cancellation guard after imports added.
CPU-only environment/input validation passed. Report builder is included and
will validate six actual MP4s using ffprobe before constructing viewing assets.
RAM report is the main process only, excluding two FFmpeg encoders.

Actual queued pilot completed exit0 from frozen8e80c88:150 frames,115.894s
worker,0.639162s mean geometry/SR per frame. Six MP4s validated by ffprobe and
full decoded frame counts. No retry. Report-generator contract hardened after
terminal in768d9e4; both new regressions pass. Exact queue/runtime/hash and
publication evidence: docs/audits/2026-10-25-pannini-roi-video-result.md and JSON.

Delivery completed in Nexo f0bad5e after distinct Astra review, preserving old
groups/URLs. All22 HTTPS hashes and six MP4 byte ranges verified with existing
authentication and prior-report regression checks. Exact activation proof is in
the adjacent result JSON; user moving-image quality acceptance remains pending.
