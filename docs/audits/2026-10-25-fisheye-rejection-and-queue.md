# Rejected fisheye, stopped render and Nexo queue handoff

Owner corrections U13/U14 supersede the earlier provisional-geometry benchmark.
The owner explicitly confirms wide/local views, both with x2plus, at most 1800
processing seconds per method and 3600 total. The earlier accepted experiment is
not recalled and its settings were not found in authorized project artifacts.

## What actually ran and stopped

Original three-way comparison:49 frames / 1.96 video seconds,137.65 wall seconds.
Later cylindrical wide/local pairs:49 frames / 1.96 video seconds each,79.07 wall
seconds aggregate. These are short comparisons, not ten-minute results.

The separate 600-second render was still running at the owner's correction.
Explicitly stopped only its named service/scope and its completion reporter:
futbol-upscale-35379808-20261025.service / run-p1457610-i30815639.scope and
futbol-upscale-report-35379808-20261025.service / run-p1461677-i30816026.scope.
All four stop commands succeeded. The post-stop GPU-process query was empty.
Other scopes/projects were not stopped.

Last worker checkpoint: 10,575 frames, 423 source seconds (7min03s),5958.13 wall
seconds (1h39min18s),42 finalized ten-second chunks (420 source seconds).
No final 600-second file existed. Full source/weights and partial artifacts were
preserved. The stopped worker left stale running status; the coordinator copied
the full original checkpoint to progress-before-owner-stop.json and explicitly
marked progress.json cancelled with status provenance and owner reason.
stopped-by-owner.json preserves exact stop outcomes. All reside in the external
ten-minute output folder; no media is committed.

## Nexo interface and current readiness

The user explicitly requested asking Nexo for queue details. Contacted the
existing Nexo task through the Codex task messaging tool. Nexo first confirmed
design-only status, then supplied docs/gpu-dispatcher.md and the local
ops/gpu-dispatcher.py status/submit/cancel interface. At that response the code
was under review, activation pending, and profiles empty. No GPU submission was
authorized or made. A RAM guard/single-worker lock is not this dispatcher.

Nexo requires a clean pinned revision, tracked entrypoint and environment lock,
fixed argv, explicit RAM/VRAM/disk/deadline/max-runs/priority/approval, and tested
checkpoint/cancellation behavior. Two 1800-second, max_runs1 profiles cover the
requested total. Nexo retains interactive priority and 6 GiB VRAM admission reserve.
Futbol's proposal is docs/gpu-queue/football-comparison-proposal.json, explicitly
not_submitted with null runnable argv/profile. The previous hard-coded600-second
worker is historical evidence, not the new approved executor. Unrelated tracked
and untracked changes remain preserved; they must not be committed just to make
a future dispatcher checkout clean.

The proposal's 1.5 GiB host RAM / 3072 MiB VRAM are tentative estimates, not approvals.
The earlier 0.95 GiB host estimate was exceeded by observed Python RSS and is not
reused. Geometry/method bounds must be included in the final measured profile.
No GPU job was launched after the stop; all new previews/fitting used CPU only.

CPU gallery registration was requested from Nexo's owning session using prepared
hash lists. Publication is not claimed until its HTTP verification is available.
See the separate CPU geometry audit for candidates, tests and remaining limits.
