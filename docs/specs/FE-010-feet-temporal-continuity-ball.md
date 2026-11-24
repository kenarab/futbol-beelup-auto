# FE-010 — Preserve feet, continuous silhouettes and the observed ball

Date2026-11-23/24. Status: implemented bounded pilot; critical comparison reviewed.
Full scene/900s acceptance failed; no full-window rollout.
Authority: owner23:48/23:49ART reports absent feet, vanishing/rigid people and
missing ball; requests moving averages using temporal continuity. Earlier
FE-008/009 diagnostics are not acceptance of these defects. Existing independent
reconstruction/scanning critic continued its explicit owner-authorized review.
No new agents or role/model substitutions.

## Findings and implementation decisions

Foot loss has several candidates: ankle+4mask-row clipping,9pixel leg tube,
largest-component selection and pose-box clipping. An ankle is not a shoe tip.
Retain observed compact shoe regions near confident ankles, extend the pose
box's bottom margin, and compare raw versus retained masks against original
images. Do not fabricate feet or call disconnected-pixel counts anatomy.

Tracking currently forgets after one5Hzsample. Add bounded memory, motion-based
one-to-one association and offline bridging only between compatible observations
separated by<=.6s. Do not hold stale cutouts indefinitely, force ten people or
merge ambiguous crossings. Separate observed, bridged and unknown intervals.

Use motion-aligned neighboring samples before smoothing. Estimate optical flow
in OpenCV as a CPUadapter; forward/backward consistency gates any propagation.
RustCLI owns association, mask policy and calibrated geometry; browser only
presents precomputed surface transitions. Current masks and RGB stay paired.
Warp within-person surface motion to reduce rigid5Hzsteps; do not present
interpolation as observed25Hzarticulation or recovered hidden body volume.

The ball is absent from the standing viewer implementation. Existing football
detector output has44696class0candidates across1800samples, not a valid trajectory.
Project/gate candidates with source image and temporal evidence; retain static
markings/lights as negatives. A bounded manually checked source seed may test
local motion propagation, explicitly labeled as seeded, not automatic detection.
Never fabricate a continuous path, airborne height or a ball behind an occluder.
Display an observed/estimated marker distinctly and expose original comparison.

## Bounded stages and acceptance

1. Compare source/raw/final feet at450 and780s plus adjacent instants. Identify
   the exact pruning stage and count lost/restored pixels, not only totals.
2. Use a12sclip near450s to check temporal association, short gaps and actual
   limb movement. Validate motion forward/backward and paired image times.
   Compare with unchanged FE-008 on identical source samples. No duplicate
   ghost bodies, stale texture, identity swaps or disappearing visible feet.
3. Show ball only at independently source-checked instants, report coverage and
   unknown/ambiguous spans. No acceptance from number of detector candidates.
4. Only after the bounded correction passes those three scene criteria, extend
   the same CPUtransform to900s. A12spilot does not fulfill the900s delivery.

CPUstage <=600s/2.25GiB each, experiment-disk reserve10GiB, pilot<=100MB,
full final<1GB. Reuse fixed existing weights/raw observations; no model install
or CUDA by this spec. Any necessary CUDA needs a concrete Nexo queue contract.
Sources unchanged; original900s/5HzPTS mapping preserved. Buffered files/chunks,
flush at block close, /proc/self/io and resource summaries, no per-frame files.

Proportional checks: Rust targeted regression for shoe preservation, crossing
and short-gap versus long/ambiguous gap; original tests; adapter corruption and
motion-consistency checks; node syntax and actual Chromium orbit/playback/seek.
Independent critic checks resulting source comparisons, feet, persistence and
ball before describing a new view as improved. Failed cases remain explicit.
No anatomy/identity/5v5 claim follows from temporal smoothing.

## Sources

Owner messages in this session, explicit project requirement. Existing engine
and observations are implementation evidence, not external standards. Local
optical-flow API from installed OpenCV; no unverified claim of accuracy on this
fisheye footage. Record input/output hashes and decisions in the task audit.

## Recorded review decisions2026-11-24

Independent critic requires feet, persistence and ball checks together. Foot
patch restores model-mask pixels in13ankle regions previously pruned; some
source-visible feet remain missing from input masks and some bases remain
coarse/green. This is partial recovery, not13validated reconstructed feet.

Twelve-second pilot nominal444..456s,60paired5Hzsamples;54short-gap/partial
surface proposals,17rejected by flow and source-overlap gates. Proposed track
fragments82 versus94on the same observed fixture is not identity accuracy.
Centered3sample foot-position average is limited to existing coherent tracks;
control-net motion comes from bidirectional image flow. No mask/RGBtime mismatch
or current full-video floor. Occluded anatomy and actual25Hzpose remain unknown.

Seeded ball tracker initially produced24candidates; reviewer found drift onto
a leg/boot in453.6/454.0s. Candidate count was wrongly called known frames in
the first metrics and is preserved as failed evidence. Publish ONLY8source-
contrasted frames450..451.4s; all others unknown. The world marker assumes a
ground plane for display and does not estimate ball height. Sourcecheckedsubset
is a local fixture decision, not training/evaluation evidence for a general model.

Reviewer00:36ART permits the critical/partial comparison after those corrections,
not satisfactory feet, identity, motion or900s reconstruction. Capture9.6s
still has deformation/fragments. Do not extend to900s merely because CPUbrowser
checks pass. See docs/audits/2026-11-24-feet-continuity-ball.{md,json}.
