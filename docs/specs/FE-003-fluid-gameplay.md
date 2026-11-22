# FE-003: fluid, deliberately coarse gameplay demonstration

Authority: owner2026-11-22,18:48ART asks to keep experimenting until something
interesting can be demonstrated, accepts a pixelated videogame appearance and
prefers people not readily distinguishable. Primary acceptance is fluent play,
not detailed person geometry. Ready after proportional coordinator review.

Status2026-11-22: implemented, two rendering trials and one styling trial
delivered through Nexo. Source/frame/codec/CPU geometry checks and stabilized
Chromium playback passed; owner perceptual acceptance remains pending. Audit:
docs/audits/2026-11-22-fluid-gameplay.md and.json.

First bounded slice: match37434351, original requested[938,942),100native frames
at declared25fps, verify actual decoder PTS/continuity rather than assuming average
file rate. Use existing8consensus depth keyframes, no new neural inference/model
installation/GPU work. Compare (1) range interpolation at fixed rays and (2)
range interpolation guided by current-to-keyframe optical flow. Both use current
source-frame color for actual player/ball motion and the SAME small camera path.
Also retain a source-motion comparison where practical. Depth at25fps is inferred
from sparse keyframes, not newly measured at25fps. Do not imply tracking identity,
score, ball trajectory, hidden-surface recovery or validated anonymization.

Core: extend existing std-only Rust CLI via a replay module, reuse existing camera
math and consensus export; no duplicate geometry implementation. Load8source-ray
depth grids from exported points. Use512square source rays/current color, derive
range from256square keyfields. Render connected colored triangles with z-buffer,
reject invalid/large-depth discontinuities, preserve holes rather than filling
unseen surfaces. Small translated camera displacement <=0.05first-reference
radius, smooth shared path. Renderer720x540,25fps,4s per method. Color posterization
and coarse source sampling are presentation; no person-recognition/privacy claim.

Python only decodes/encodes viaFFmpeg, invokes installed OpenCV DIS optical-flow
API, packages flow/current RGB/source timing and report. Flow is2D correspondence,
with bounded displacement/photometric reliability heuristics; not new depth truth.
OpenCV official DIS/DenseOpticalFlow docs retrieved2026-11-22,4.x resolves4.13.0;
installedOpenCV4.14.0 interface checked locally. Compatibility/version difference
recorded, not silently treated as identical documentation. Pin local tool versions.

Bounds per run:100frames, CPU flow4threads/encoder2threads, wall180s per stage,
scratch<=1GiB, RAMdata<=1GiB, final<=0.1GiB. Buffer binary blocks inMiB, flush at
close/every3s, collect stderr in RAM then one log file; record/proc IO where possible.
TMP/TEMP/TMPDIR always~/home.codex/tmp; final media under configured data root.
Preserve original media, past experiments and unrelated dirty files. No extra
agents; publish only through Nexo grouped with football reports.

Checks: calibrated ray-grid recovery, interpolation/flow direction and constant
sphere/plane fixture, triangle depth discontinuity/z-buffer checks; actual native
frame PTS and hash/continuity evidence; no source frame omitted from this bounded
clip; full100-frame decode per output; inspect multiple video frames and short
motion strips for temporal artifacts; compare shared camera and source motion.
Structural/continuity tests do not establish perceptual fluency. If the first
attempt is unhelpful, inspect and adjust a bounded renderer/flow choice, record
the reason and produce another trial before selecting a demonstrable result.
Do not just animate the camera over2fps player states and call it fluent play.

Presentation: local report with complete playable previews and source-time labels,
explicit current-color/sparse-depth distinction, no identity labels. Request Nexo
publication only after output/hash/frame verification. Owner quality acceptance
remains separate from agent motion inspection and source-time checks.

Trial2 decision after inspecting trial1:32-level RGB steps create broad color
bands on the pitch. Retain native-frame color with2x nearest pixel presentation;
test a raised small camera path with component limits lateral0.10/up0.10/back0.08
times the fixed reference (norm<=0.17), versus trial1lateral0.04/vertical0.01.
Reuse verified current-to-key flows rather than recompute them. This jointly
changes style/viewpoint for a demonstrator, not an accuracy comparison or proof
that flow itself improves geometry. Native source timestamps range27..51ms steps;
output25fps retimes all100frames without dropping/repeating them, retaining exact
source PTS and measured maximum drift21ms. Do not describe the input as constant25fps.

Trial3 presentation: apply installed OpenCV stylization(sigma_s40,sigma_r0.25)
to each already-rendered raised/interpolated frame, then the same360x270nearest
pixel presentation. Reuse trial2 geometry and motion; pipe styling to FFmpeg
without another set of raw render files. Keep natural and stylized previews;
stylization may flicker and is not a person-anonymization guarantee.
