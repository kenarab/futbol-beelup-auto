# Photographic background and sparse3D actors

Authority2026-11-23: owner rejects even10% of the52GB dense forecast, requests
about1%, then specifies: keep photographs adjusted to angle for background;
use3D for players, ball and goals. This supersedes dense full-scene/per-frame
archival as production direction. Hard target<=500000000B total derived package
for900s, including viewing video,3D/motion data,background and metadata. Original
corpus media stay preserved separately; do not count a pointer as a portable copy.

Representation: background photograph(s), lens/pose and reprojection parameters,
no stored per-frame background point/depth maps. Only player visible surfaces,
ball and goalposts have3D geometry. Fixed goal geometry stored once. Dynamic actor
geometry/movement compressed by temporal differences, local coordinates and
bounded quantization; body colors may be simplified for the accepted videogame
style. Avoid storing all neural views. Original GPU probe remains diagnostic
evidence; no new inference authorized merely by this spec.

Bounded first video pilot:3s at source1500..1503(match37434351),75native frames,
existing GPU geometry at1500.0s and calibrated lens/approximate metric camera pose.
This is later than the reported kickoff1080, not the rejected938warmup sample;
match-phase/interesting-play status still not manually verified. No score claim.
Use fixed-camera background median from the existing prepared frames. Initial
actor labels/feet may be analyst annotations; distinguish those from detections
and owner labels. OpenCV GrabCut/flow/color candidates are hypotheses, not confirmed
player/ball tracking.3D height of airborne ball remains unknown from this pilot.

Rust CLI owns ray/ground/actor/camera/render/packing logic, reusing existing camera
primitives. Python adapts codecs and OpenCV masks/flow. Native25fps texture/motion
timing retained and source PTS recorded. Existing one-frame neural shape warped
with correspondence is inferred temporal geometry, not75independent3D estimates.
Reject low-confidence correspondence rather than invent hidden geometry. No
complete backside-body claim. Background angle reprojection is a photograph warp,
not recovered background depth; any ground-plane assumption must be explicit.

Shadows: do not extrude pitch shadows into player meshes. Compare object masks
with original frames, retain dark kits/feet/ball, and leave ambiguous classification
explicit. Goal/photo removal may use inpainting and is a synthesized viewing layer,
not original evidence. Preserve unmodified source snapshots and masks for review.

Budget:<=300s CPU,<=1GiB working RAM estimate,<=1GiB transient experiment disk,
<=10MiB final3s pilot package, buffered packed files/close or1–5s, measure IO/RSS.
No new CUDA/job/temporary MemoryHigh expansion in this CPU slice. Runtime/model
sources remain pinned to existing GPU/codec evidence. Actor-local quantization
must be tested against a stated error bound; never call it lossless geometry.

Acceptance: actual short video and native timestamps; photographic background
with independent3Dplayer/ball/goals; source/mask/representation comparison;
measured total final bytes and conservative900s projection<=500MB or explicit
failure. Synthetic tests for projection, local-coordinate quantization/roundtrip,
scene/actor ownership and malformed input, plus established engine regressions.
Visual human review of fluency, silhouettes/shadows and modest camera movement
before any full campaign. Hard output budget enforced before extending duration.

## Measured prototype and design decisions

Status: bounded prototype implemented/measured, not accepted for full production.
75native frames span1500.0..1503.13s; last nominal40ms yields3.17s export. Original
timestamp jump0.2s is preserved with VFR output, not described as a proved missing
source image. Initial strict cadence check failed; no source media was changed.

Visible body surfaces are upright actor planes anchored to calibrated feet with
existing neural depth relief limited to15cm, not closed human meshes. Far-player
GrabCut masks required two analyst foreground polygons. Dark-kit hue suppression
was rejected because it erased black shirts. This is assisted segmentation, not
validated automated tracking or a light-source model. Ball height is a grounded
assumption;73/75candidate availability is not detection accuracy.

The local3D actor stream stores quantized positions as modulo-u16 temporal deltas,
RGB332 viewing colors, within-player triangles/ownership and ball records. Header
FHACTOR1,nf/nv/nt/na:u32;origin3/step3:f64;faces:u16[nt,3];owner:u8[nv]; each frame
PTS:f64,position_deltas:u16[nv,3],colors:u8[nv],ball_visible:u8,ball_xyz:f32[3].
Gzip is byte-lossless for this already quantized representation. Quantization
error is numerical, not physical calibration accuracy. Camera/background/goal
parameters stay in scene.json; photo and preview are separate files.

Result947295B package, actor stream359235B(raw)/257598B(gzip), preview487588B,
669vertices/949triangles, ten actors represented, max quantization error0.157mm.
Projection223757909B for22500nominal frames, static photo/scene only counted once;
long-term motion/mesh/bitrate stability unmeasured. No new CUDA or memory increase.
CPU7.6047s, peak RSS544096256B. Evidence/publication audit records exact files,
checks and limits. Manual visual acceptance, global shadow/ball accuracy and900s
production with recurrent3D anchors remain required work.
Full-duration implementation must pipe rendered frames to the encoder in bounded
blocks; do not scale this pilot's raw-RGB diagnostic file to the complete match.
