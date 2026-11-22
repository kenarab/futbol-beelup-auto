# FE-003: optical sweep comparison over four seconds

Status: implemented; bounded CPU/video/HTTP checks passed2026-11-22. Owner visual
acceptance and3D accuracy remain pending. Proportional review: @agente_coordinador
self-review, building on the already authorized Fable specialist report; no new
independent agent execution for this slice. Evidence: docs/audits/2026-11-22-optical-sweep.md.

Owner2026-11-22 requests two/three alternatives over seconds of footage, with
precise dataset frames to follow. Refinement: move the interpreted camera, use
corners outside another view and exploit fisheye angular coverage for interpreting
space. Test that proposal explicitly, not only an isolated still or a disclaimer.

First deliverable: three temporal alternatives from the same existing MoGe2
ViT-L outputs for match37434351, requested seconds938,938.5,...941.5, interval
[938,942). Geometry updates2fps, camera sweep/render24fps; no synthetic depth
interpolation. Same camera path, common source-ray grid and first central-frame
presentation reference in all alternatives. Requested times remain marked as
legacy requested seconds, not verified actual PTS. Future owner-selected frames
will form a separate evaluation dataset; do not claim benchmark quality here.

Alternatives share the SAME neural model deliberately, isolating the optical
sweep/fusion contribution rather than confounding model and view changes:
1. Central rectilinear view only: source regions visible to the central crop.
2. Nine-angle sweep, one valid estimate per original ray from the closest valid
   view axis. Existing per-view scale alignment is inherited, not metric truth.
3. Nine-angle sweep with one consensus range per ray: fit a connected overlap
   graph of log-scales on the first frame, centre anchored, freeze it over the
   sequence, then median across valid contributors. Log residual and source-ray
   coverage reported. This is a local design inspired by ray-domain consistency,
   not an implementation or accuracy claim of360MonoDepth.

Measure source pixels covered by each alternative, additional ray coverage from
the sweep, contributors and overlap log residual. Show the optical sweep plus a
small translated inspection camera so estimated structure and holes are visible.
Generated inspection positions are visualizations of inferred geometry, not extra
observations; indicate their camera path. Original appearance thumbnails/source
view directions provide context for the corners incorporated. No hidden-surface
completion or validated metric3D claim.

Architecture: minimal std-only Rust CLI engine owns ray unprojection, common-ray
resampling, scale graph, fusion and camera rendering. A Python adapter only packs
existing NPZ/JSON arrays into one binary block, invokes the engine and encodes
its raw RGB video using existing FFmpeg. No new generic platform or replacement
of unrelated legacy camera/roster/viewer work. Pinned Rust toolchain recorded.

Bounds:8frames x9existing views, source1024square, common ray grid256square,
output three432x324 panels (1296x324),96frames at24fps =4s per rendering path.
At most two4s previews (optical orientation sweep and translated inspection),
CPU2threads for codec, wall300s per processor run, outputs<=0.5GiB, scratch<=1GiB,
no new neural inference/GPU/model install or weight download in this slice.
Buffer binary transfers/output in MiB blocks, flush every1–5s or close, no row
fsync; all scratch/logs in ~/home.codex/tmp. Preserve all existing arrays/pages.

Prototype native-fisheye UniK3D-S is a distinct future comparator. Nexo confirmed
no worktree selector yet; root's unrelated tracked dirt must be preserved and
cannot be committed/stashed merely for GPU admission. No direct CUDA, root change,
project alias or quota increase. This comparison fulfills the requested2/3
alternatives while that separate interface is pending.

Checks: Rust unit fixtures for calibrated fisheye ray round trip, same-ray depth,
known log-scale recovery, median/ownership and coverage; Python binary-format and
end-to-end synthetic sequence checks; real engine run on existing outputs;
96decoded frames/codec/duration per preview; hash/source preservation; local HTML
no external network dependencies. If exposing semantic report suffixes requires
viewer filename support, add a narrow suffix pattern retaining numeric intervals,
path-traversal rejection and exact file serving, with scoped regression tests.

Acceptance: owner can inspect both moving previews and the three alternatives
on one local self-contained report; source-ray coverage gains measured and model/
view/fusion assumptions explicit. Passing structural tests does not validate3D
body accuracy. Report failure/inconclusive results without expanding the window.

Local decisions recorded before marking the slice ready: reuse saved inference
to isolate angular coverage, retain one surface sample per calibrated ray, freeze
the overlap graph at the first frame, use identical paths/scales and preserve
unrelated tracked work. Post-run review: all samples rendered, no original files
changed, no new CUDA admission attempted. A zero-translation rotation tests
coverage only: ownership and consensus share RGB/ray directions and consequently
have the same ideal projection there; finite splats can differ at collisions.
Translated inspection tests their estimated geometry;
it is not an independent observation or a validated ranking.
