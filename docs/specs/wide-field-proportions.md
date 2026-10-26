# Goal proportions and wide-field projection

Status: comparison delivered; physical calibration pending,2026-10-25. Owner: @agente_coordinador.
U18: owner accepts improved verticals but goals look oversized, suspects a
horizontal adjustment, asks best practices for these videos. No full video,
GPU experiment or accepted physical calibration is implied.

Evidence distinction: code uses equal x/y focal scale and square pixels. A138deg
rectilinear viewport inherently magnifies angular differences toward the edges;
this is a plausible contributor, not proof that the lens model is correct.
Fixed f363 and gravity from prior preview are still provisional. Do not stretch
one image axis to fit guessed goal dimensions. Physical dimensions are unknown;
an optional question has been sent without blocking comparative image work.

Bounded experiment: reuse exact source image/time and gravity basis, at most
three CPU-only new stills: basic Pannini d1 wide138deg and two goal-centered
rectilinear views70deg. Same square-pixel output1280x720 and single remap from
original. Reuse old rectilinear wide as reference; no lens/gravity refit. Record
actual framing, visible post endpoints and apparent width/height (image-space,
not physical dimensions), source hash, maps and timing. Pannini preserves ideal
verticals but bends other lines; it is a viewing candidate, not a metric image.
Narrow views omit global context and are fixed, not automatic ball following.

Acceptance: compare all candidates in a versioned Fútbol web report with source
references and explicit recommendation: calibrated local perspective for future
analysis/ball-following exports, wide projection for viewing context. This is a
local design recommendation, not a claim that all football models require an
undistorted image. Preserve originals, calibrated coordinate/time mappings and
old reports. Quality/scale validation requires independent lines/frames and known
geometry or a suitable calibration target; this pilot establishes neither.

Verification: synthetic projection/inverse tests, d0 equivalence to rectilinear,
vertical-line property and finite maps. Inspect all stills and measure coverage.
Distinct review of content/registry; reuse unchanged Nexo viewer tests; restart
only project-files.service and authenticated TLS hashes/links401/404. No GPU.

Primary references retrieved2026-10-25:
- Sharpless/Postle/German2010, Pannini, DOI10.2312/COMPAESTH/COMPAESTH10/009-016,
  https://diglib.eg.org/items/29b67abe-d80e-4010-a065-e8292a8c65ef (publisher
  search record accessible; direct fetch403). Supports wide-angle tradeoffs.
- Hugin official General Panini documentation, geometry/parameters/applications,
  https://hugin.sourceforge.io/docs/manual/The_General_Panini_Projection.html.
  Supports vertical preservation and curved transverse horizontals. Basic d1
  implementation is a local subset, not all Hugin squeeze controls.
- OpenCV4.13 fisheye docs, model/calibrate/initUndistortRectifyMap sections,
  https://docs.opencv.org/4.13.0/db/d58/group__calib3d__fisheye.html.
  Supports separating lens intrinsics/distortion from rectification/output map.
Exact70deg/local framing and the three-still cap are local experiment decisions.

Outcome: three CPU candidates generated and visually inspected,2targeted tests
passed, distinct Codex gpt-6-astra review found no blockers. All seven registered
report/image hashes verified by HTTPS. Owner image/physical-scale acceptance
remains pending; see docs/audits/2026-10-25-wide-field-proportions.md.
