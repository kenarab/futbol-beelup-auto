# FE-003: freely inspect the consensus reconstruction

Authority: owner2026-11-22 accepts consensus appearance, asks for ten-minute
processing time and the actual3D result with a freely movable camera in the
observed region. Status: implemented; ready before coding after proportional @agente_coordinador review;
reuse the existing ray-domain consensus, not a different reconstruction.

Implementation update2026-11-22: local export and Chromium/SwiftShader camera/time
checks passed. Nexo publication is tracked in the audit rather than inferred from
local success. Evidence: docs/audits/2026-11-22-interactive-consensus.md and.json.

Scope: eight saved source requests938..941.5 at2fps, same nine-view MoGe2 and
calibration as the optical sweep audit. No new neural inference, CUDA, weights
or ten-minute execution. Preserve original media, inference arrays and reports.
Add a CPU Rust CLI points-only export using the EXACT existing consensus branch,
one visible surface point per valid original ray, float32 source-camera positions,
RGB and chosen-view ID. Freeze the same first-frame graph and display reference.
Binary interchange version/magic, dimensions and trailing data validated.
Do not trim far points, normalize each frame, interpolate geometry or fill holes.

Viewer: reuse locally pinned Three.jsr128/OrbitControls, no CDN. Dedicated small
consensus page, eight-step time slider/playback, drag to orbit, right-drag/pinch
to pan, wheel zoom, return to original camera, adjustable point size. Original
camera uses the saved central basis. The same camera pose persists through time.
User can inspect sides freely; unobserved surfaces remain empty. Name the output
as an estimated visible-surface point cloud, not a closed mesh. Export the actual
first-frame colored binary PLY model and retain all eight float32 clouds. Show
clear WebGL initialization failure instead of an unexplained blank page.

Native Rust owns reconstruction/serialization; Python packs the display container
and timing evidence, JS owns visualization/camera controls only. Separate local
flat bundle matching Nexo's declared CSP contract; no autonomous data-URI variant
is required because the same bundle runs on a project-only loopback preview. Publish only
through Nexo, grouped with existing Fútbol reports; original comparison retained.
All temporaries/caches/logs~/home.codex/tmp; derived data in configured data root.
Buffers>=MiB, flush at close/every3s, few block files, record/proc/self/io. Pilot
CPU wall<=120s, scratch<=0.3GiB excluding reused input block, output<=0.1GiB.

Runtime estimate: compute from eight recorded CPU per-view inference timings,
explicitly distinguish inference from fusion/export, record sampling assumptions
and input hashes. Do not invent GPU speed or promise capacity from weight size;
GPU remains under Nexo dispatcher, pending valid admission and bounded benchmark.

Checks: Rust existing units; synthetic uniform-sphere points export checks known
range/color/count and no RGB render intermediates; malformed/truncated/trailing
cloud rejection; real consensus counts match the accepted comparison exactly;
all finite positions/RGB/IDs, fixed reference, model PLY vertex count. JS syntax,
camera/time controls runtime checks with real local renderer when available;
Nexo scoped publication/HTTPS/resource checks. Structural checks do not establish
visual acceptance or depth/body accuracy. Audit and atomic commit preserve all
unrelated working-tree edits.

Packaging decision: server model-938.bin contains binary PLY and the HTML download
attribute suggests model-938.ply; this preserves Nexo's existing .bin admission.
Points scale with viewport width relative to the comparison's432px panels; the
user can vary their display size. This changes presentation, not geometry.

Owner feedback2026-11-22,18:30ART: the large apparent voxels make the current
interactive output insufficient as a useful3D reconstruction; slight camera
motion following a play is only a potential use, not accepted quality yet.
Do not treat earlier consensus-video appearance acceptance as acceptance of this
interactive3D result. This pilot used518x388views and256x256common-ray sampling,
without Real-ESRGAN before inference. Rendering density/point size and inferred
surface quality must be assessed separately before claiming an improvement.
