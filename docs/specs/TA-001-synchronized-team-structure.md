# Synchronized video, top view and inspectable schematic 3D

Status: implemented and browser-verified2026-11-23; tracking/team accuracy and
good-play prediction remain unvalidated. Coordinator review recorded below.
Owner feedback14:05–14:07ART rejects the schematic/mannequin representation as
the main visual result. Retain only as a historical diagnostic. FE-006 restores
the accepted sweep-with-consensus and illustrated finish; do not resume schematic
bodies as a substitute for that output. Top view remains an auxiliary request.
Authority: owner feedback2026-11-23: the full export does not visibly demonstrate
3D; show a simultaneous vertical/top view with the players of each team and
analyze formation structure as a possible signal of good plays. This supersedes
acceptance of the almost-static FE-005 movie as a useful 3D demonstration.

## Slice and architecture

Reuse all900s of FE-005 detections/actor boxes/foot estimates, source/presentation
timeline, scene calibration and existing full movie; no new GPU inference or
full-video encoding. Python is the bounded codec/photometric adapter, Rust CLI
owns deduplication/tracking/team evidence aggregation/spatial metrics, JavaScript
only presents the outputs and synchronizes views. Use existing pinned Three r128
and OrbitControls, no CDN/new service/dependency. Publication goes through Nexo.

Deliver one local interactive report: the full900s movie beside an orthographic
top-down pitch and a genuine orbitable 3D schematic showing goals and upright
anonymous player meshes at the same estimated positions. Shared time/play/pause/
seeks; camera pose stays independent of time. Clearly distinguish observed player
positions from generic assumed-height bodies: no recovered anatomy, hidden-side
texture, ball flight or body pose claim. Include a top/camera reset. No assertion
that the previous movie itself is volumetric reconstruction.

Team assignment uses source shirt appearance and temporal evidence, white versus
dark/colored for this match, with neutral unknowns and confidence. No forced5+5,
no pseudonym recognition. Existing local roster37434351 is authority only for
team labels/expected sizes and reported kickoff1080s, not frame-level identities.
Deduplicate overlapping view detections before analysis; show observed counts and
uncertainty, never fill missing players with invented coordinates. Foot positions
inherit the approximate metric calibration. Do not modify foreign roster/viewer
or isometric experiment files. No subagents/reviewer models launched.

## Formation interpretation

Descriptive first: team center, observed length/width, occupied convex-hull area,
nearest-opponent separation, and geometric unblocked links between teammates.
Thresholds are explicit local heuristics, not learned success probabilities.
Separate observed-team summaries from complete5+5frames. Suppress play candidates
when team membership/coverage is insufficient or in source900..1080warmup.
Rank candidate windows by changes in these descriptors only when the
coverage gate passes. Label them unvalidated structure-review candidates, not
goals, possession, pass completion or predicted good plays. No causal/predictive
claim without held-out manual good-play/non-play labels and a temporal test.

Research basis: SoccerNet-GSR CVPRW2024, minimap localization/team affiliation;
Fernandez/Bornn Wide Open Spaces2018 sections2–3, off-ball space generation and
models using player movement, ball position and space value. These are external
research references, not adopted runtime models or validation for amateur fisheye.
Without a reliable ball track, do not call geometric proximity pitch-control,
possession or expected goals. Source mapping in docs/SPECIFICATIONS.md.

## Inputs, limits and output

Read the frozen full-37434351-20261123/complete-export-v2 package and existing
detector evidence under the authorized experiments root; source original intact.
At most1800analysis instants over900s, no repeated neural calls. Keep source and
presentation timestamps separately, show maximum geometry sampling gap. Process
one streamed RGB frame at a time; bounded logs1–5s, no raw full-video disk file.
Outputs only in experiments/futbol-beelup-auto/tactics-37434351-20261123, estimated
<10MB new viewer/geometry data, existing275MB movie referenced/reused; hard100MB
new artifacts, preserve disk10GiB safety margin. Temporary profiles/caches/logs
under home.codex/tmp. Measure wall/RSS/IO; no GPU quota/profile changes.

Publication contract: flat HTML, pinned JS, <=8MiB binary files with exact format/
SHA/size, interactive scripts/binaries per group, reuse the already published full
MP4 by same-origin URL. Do not enable global scripts, CDN or arbitrary fetches.
Nexo reviews/configures the exact group; no raw observations publicly exposed.

## Acceptance and checks

1. A user can rotate/zoom the schematic scene, see geometric goal posts/players,
   and compare the same instant with video and top view, including899s.
2. Complete900s geometry timeline; source mappings retained, monotone and bounded.
   No connecting/animating tracks over long gaps or between different IDs.
3. Both teams have distinct colors plus labels/shapes; unknowns remain neutral.
   Show classification/position uncertainty and coverage. Inspect shirt/position
   samples across beginning/middle/end; no claim of validated per-player accuracy.
4. Spatial metrics have synthetic regression cases for deduplication, team swaps/
   unknowns, hull geometry and blocked/unblocked links, plus warmup/coverage gating.
5. Browser test: real3D render, orbit changes camera, top view shares current IDs/
   positions/time, play advances both, pause/seek120/450/780/899s, camera pose stays
   after seek, original-source mapping correct, no JS error or remote dependency.
6. Verify bundle hashes/limits and interpretation labels; preserve useful summary
   evidence in repo, no media/weights. Run rustc unit tests, Python/Node syntax,
   exact browser check and diff whitespace check. Publish only frozen bundle after
   checks. Record limitations and owner acceptance separately.

Coordinator decision: implement the linked visualization and descriptive metrics
now from cached evidence. The hypothesis that formation changes predict good plays
remains an evaluation task; lack of reliable ball/possession labels is explicit.

## Execution review

Actual full-window processing:1800geometry instants/15649retained observations.
Three bounded CPU photometry variants compared: source-rectangle torso, assumed-
height torso, matched calibrated-detector-view torso. The last avoids relying on
body height to sample shirts. Conservative final evidence thresholds:white>0.75,
dark>0.25 withwhite<0.4; conflicting/insufficient evidence remains unknown.
Track fragments3025;10420observations assigned a provisional team, not an accuracy
percentage. Zero exact5+5unknown-free post-kickoff frames; no candidate good plays
or probabilities are produced. Descriptive metrics use only observed players.

21Rust and4Python checks passed; Chromium checked actual3D meshes/triangles,
camera orbit, shared top/3D positions and source time, playback and seeks through
899s. New flat report1307781B, reuses existing900s MP4. No new GPU inference,
weights or quota changes. Quality acceptance remains with the owner; geometry/
team corrections and ball/possession evaluation are required before prediction.
