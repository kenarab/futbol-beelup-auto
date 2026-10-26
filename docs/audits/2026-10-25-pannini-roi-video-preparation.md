# Version 2 video pilot preparation

U21 authorizes bounded moving examples, specified before implementation in
pannini-roi-video-pilot.md. Executor model: none; independent reviewer: Codex
existing gpt-6-astra agent, read-only under the owner's review authorization.
Only new experiment files/specification mapping changed. Original archive,
previous outputs and unrelated untracked Nexo monitoring notice preserved.

CPU extraction verified full archive SHA256
294f0c996c916818c66a33a931960ab169a029d6b4d7d726fee57be6190cc27d.
Three groups of 50 consecutive frames, actual PTS ranges900.480–902.440,
1200.640–1202.601,1470.647–1472.588. No duplication/interpolation on extraction;
viewing exports explicitly normalize to25fps. External input manifest SHA256
5c6a5da6b6e2c1d5c2a2c63c0f868ffcf706229592947cf4ff64a37369808355.
Extraction argv/log and150 PNG hashes retained in external inputs.json. Logs
and staging use ~/home.codex/tmp, with no other temporary root.

Approved checks completed:
- .venv/bin/python -B -m unittest discover -s experiments -p
  test_pannini_roi_video.py -v: four tests PASS,3.291s. Exact PTS/order/hash
  rejection, CPU H264 count/rate/shape/BGR color order, real SIGTERM during work,
  and real SIGTERM with a nonreading encoder/full pipe. No model/GPU calls.
- .venv/bin/python -B experiments/pannini_roi_video.py --check: PASS,
  validated_cpu_only,150frames, unchanged locked package hashes/versions and
  x2plus weights. gpu_initialized:false. Repeated only after review correction.
- git diff --check: PASS. Existing geometry/native2x/global-tile regression and
  actual CUDA compatibility from the previous still pilot reused unchanged.

Review correction: blocking stdin writes could stall cancellation when FFmpeg
stopped consuming. Replaced with nonblocking os.write/select timeout0.1s and
checks between partial writes, with the dedicated regression. Guard added after
imports/thread setup before any CUDA load. Main-process peak RSS excludes FFmpeg
children; reporting explicitly distinguishes it. Independent Astra found no
other blockers, retaining actual MP4/runtime/resource validation for the pilot.

Prepared new official profile futbol-pannini-roi-video-v1, entrypoint
experiments/pannini_roi_video.py, same environment lock. One run290seconds plus
10seconds dispatcher kill grace, internal280seconds, RAM1.5GiB/VRAM3072MiB,
scratch0.5GiB/outputs0.5GiB. No fallback/retry/direct CUDA/codec experiment.
Freeze final clean tracked HEAD once committed and submit only after Nexo
registers this exact reviewed revision. Untracked monitoring notice is outside
tracked-clean policy. No video GPU run at this preparation commit.

CPU report builder verifies completed run and six ffprobe H264 exports before
copying18 original outputs and rendering three lossless detail panels and HTML.
It does not run inference or alter input outputs. Verification command:
.venv/bin/python -B experiments/build_pannini_video_report.py --run <completed>
--output <new external report directory>. All media stays out of Git. Nexo
publication and independent delivery review remain pending actual results.
