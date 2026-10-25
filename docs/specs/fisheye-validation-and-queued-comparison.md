# Validate fisheye before a queued one-hour comparison

Status: CPU geometry review only; GPU execution awaits owner geometry review
and Nexo's dispatcher contract. Requested 2026-10-25.
Authority: U13/U14 in the source register.

The owner rejects the provisional cylindrical examples and replaces the
ten-minute render request with one hour TOTAL processing, at most30minutes per
method. Stop the previous render and completion reporter; preserve partial
segments and report actual elapsed/source durations separately. No failed
geometry is accepted because a video encoded successfully.

First search authorized project artifacts/history for the previously accepted
dewarp settings. If unavailable, say so. Prepare only CPU still-frame previews
from the earliest match35379808, nominal 20:20 (combined-media900.48s). Compare
the original and rejected geometry against at most six rectilinear candidates,
recording input lens assumption, FOV, yaw/pitch/roll, output shape and source
hash/time. Use aspect-consistent FOV. Inspect straight field boundaries/goalposts,
goal coverage, stretched people, black regions and horizon before proposing a
replacement. An attractive view is not a calibrated lens model. No upscaling,
new model, automatic ball tracking or full-video export in this first step.

Measured follow-up after the six candidates: their wide edges remain stretched.
Fit at most one effective equidistant focal parameter against the near painted
sideline, with image center fixed at 512,512, using recorded manual search seeds
and selected pixels. Visually verify those pixels before interpreting residuals.
Keep the fitted-line metric separate from independent lens validation; one line
does not establish full calibration. Render a wide/local CPU pair from that
single measured parameter and inspect other field lines/goals and player shape.
Do not overwrite a registered gallery or claim approval from a lower fit error.

Present original/rejected/new views together, with exact filters and a brief
reason for any recommended candidate. The owner must validate geometry before
spending GPU time. Previous x2plus model selection stands; the correction is
rejected. The owner subsequently explicitly selected wide/local views, both
using x2plus, with thirty minutes processing per method. The owner cannot recall
the earlier accepted experiment's file/settings; do not claim to reproduce it.

Future bounded comparison: choose common source seconds from measured costs,
including warm-up, projection, inference, encode and verification. Enforce both
1800-second per-method and3600-second aggregate execution limits. Queue wait is
reported separately; do not represent one hour of source footage as one hour of
compute or promise an exact input length before measurement. Reserve verification
time within the cap; stop with explicit partial state rather than exceed it.

All GPU jobs must enter Nexo's shared queue. The RAM quota launcher and local
GPU lock alone are not a dispatcher. Request the actual submit/status/cancel
interface, idempotency schema, approved worker profile, resource estimates,
priorities/lease, deadlines and checkpoint/result contract from Nexo. Until that
interface is supplied/operational, prepare a proposal only: no direct CUDA or
systemd launch and no claim that work is queued. Do not implement or modify
Nexo's dispatcher from Futbol. Preserve priority of Nexo interactive services.

Verification for this slice: exact targeted service/scope stop, preserved
progress snapshot and segment inventory; CPU source/preview filters and images;
request/response evidence with Nexo; documentation whitespace and scoped commits.
GPU/model tests and the one-hour comparison remain deferred to the stated gates.

Nexo response,2026-10-25: dispatcher contract is now in Nexo/docs/gpu-dispatcher.md,
but still under review/not activated, with no approved profiles. It requires a
clean pinned checkout, tracked entrypoint/environment lock, fixed argv and explicit
resource/deadline/approval fields. Prepare two profiles (wide/local),1800seconds
and max_runs1 each, for a3600-second aggregate ceiling. Proposed1.5GiB host RAM
and3072MiB VRAM remain unapproved estimates. Nexo reserves VRAM for interactive
attention; Futbol cannot bypass that reservation. Do not submit before activation
and the owner geometry gate. Preserve unrelated working-tree changes rather than
committing them merely to satisfy the future clean-checkout requirement.
