# Pannini ROI and x2plus operation order

Status: GPU pilot completed; owner visual validation pending,2026-10-25. Owner: @agente_coordinador. U19: owner selects Pannini,
wants only a central part of the scene and authorizes several video stills to
compare framing/upscaling/projection alternatives with documentation references.
This approves a bounded new still-image GPU pilot through Nexo, not a full video.

Input: first complete match35379808, original1024x1024; three frames near prior
20:20,20:25,20:29:30 recording labels (media900.48,1200.64,1470.64s; actual selected
PTS recorded). Fixed provisional f363 and accepted viewing candidate Pannini d1,
previous gravity basis; this is not physical camera calibration. Select central
rectangle x320/y140/w640/h360 within1280x720 Pannini138/cy100 canvas. Effective
horizontal angular span is about76deg. No automatic ball tracking in this pilot.

All methods output the same1280x720 viewport with coordinate-center conventions
explicitly tested. Use selected x2plus weights SHA49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb,
native2x, CUDA0 FP16,batch1, core256/context32, no download/fallback/face restore.
- A: project full Pannini canvas, x2plus all tiles, then crop target2x rectangle.
- B: compose framing/Pannini, compute only tiles intersecting target ROI with
  identical globally anchored cores/context as A, then stitch/crop target2x.
  This checks speed/equivalence without changed tile phase or discarded context.
- C: inverse-map ROI to original, select source bounding rectangle plus context,
  x2plus that raw region, then Pannini sample final2x viewport. Preserve the full
  camera model: cropping changes principal-point offset,2x changes focal/center;
  do not treat the raw crop as a new centered fisheye image. Half-pixel scaling
  convention ((pixel+.5)*2-.5) is explicit and tested.
Include non-neural interpolation reference and input images, labeled separately.

Three frames × three methods, at most one queue run and590seconds worker wall
plus10seconds dispatcher termination grace. Record geometry/inference/read-write
and model load times separately; queue wait separate. Reuse already extracted
source frames, validate hashes/model/environment, output per request; preserve
atomic progress after each method, stop on SIGTERM/deadline with partial state.
RAM1.5GiB, VRAM3072MiB, scratch0.5GiB, outputs0.5GiB are estimates for admission,
not kernel VRAM limits. One Futbol worker. No automatic retry or queue bypass.

GPU geometry: precompute maps on CPU; apply bicubic grid_sample on CUDA using
align_corners=False, consistent zero-border handling. This differs from earlier
OpenCV Lanczos stills and is held fixed across current alternatives. Validate
CPU coordinate math/crop coverage/identity and deterministic tile selection with
synthetic tests before submitting the actual reviewed profile. Capture actual
CUDA allocator peaks and process/device observations in the run evidence.

Acceptance: tracked bounded worker/environment reference, independent review,
Nexo-approved profile and queued execution; same viewport/time/model across
methods, A/B image difference measured, quality review on players/ball/lines,
measured runtime/memory and explicit incomplete/cancelled status. Publish a new
versioned report in Fútbol, preserving prior reports. Photometric no-reference
metrics alone do not establish recovered detail or event accuracy.

Nexo contract at review: root pinned to project registry, HEAD exact and tracked
files clean; alternate worktree unsupported. Existing unrelated source mappings
must not be hidden/moved or committed merely to satisfy launch. Prepare reviewable
work and coordinate their separate authorized closure before GPU submission.

Primary sources retrieved2026-10-25:
OpenCV4.13 geometric transforms, inverse-map/remap/interpolation:
https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html.
Real-ESRGAN upstream utils.py and inference_realesrgan.py, tile_pad/pre_pad,
x2plus/native2x and outscale separate Lanczos resizing:
https://github.com/xinntao/Real-ESRGAN/blob/master/realesrgan/utils.py and
https://github.com/xinntao/Real-ESRGAN/blob/master/inference_realesrgan.py.
Hugin General Panini view direction/FOV:
https://hugin.sourceforge.io/docs/manual/The_General_Panini_Projection.html.
PyTorch2.14 grid_sample coordinate/padding semantics:
https://docs.pytorch.org/docs/2.14/generated/torch.nn.functional.grid_sample.html.
These support primitives, not a universal optimal SR/projection order. The
three-way controlled comparison is a local experimental design. Installed torch
version is recorded separately; compatibility is tested, not inferred from2.14.

Review corrections: earliest module clock includes NumPy/preflight/import time;
internal deadline580s reserves10s of the590s profile for final checkpoint/teardown,
plus dispatcher10s termination grace. Set sys.dont_write_bytecode=True before
local imports because profile policy requires script as argv[1] (no -B there).
Install handlers before preflight, create running checkpoint before CUDA imports,
check after model load and before completion. Real SIGTERM fixtures cover both
tile processing and finalization after last output, not only a boolean flag.

Prepared worker reviewed by Codex gpt-6-astra, corrections resolved, three CPU
tests and environment/input check passed. Native viewport previews are published
with explicit no-SR status; seven-file HTTPS verification passed. No GPU request
is submitted and no profile registered. Owner closure question remains pending.

U20 supersedes the pending closure note: owner authorized clean checkout and
tests. Historical archive documentation closed independently in2a3185d/9bef30b,
without media/catalog changes. Pin the final clean HEAD for profile registration;
freeze tracked files until the queued worker reaches a terminal state. The
untracked Nexo-owned monitoring notice remains preserved and is outside the
dispatcher's tracked-clean check. No GPU job has run at this readiness commit.

Executed result supersedes readiness notes above: the registered single request
completed exit0 with frozen b55e7c1. Three images,15.949s worker time, CUDA
projection and x2plus. A/B identical in all pixels; mean method1.599/0.627/0.389s.
See docs/audits/2026-10-25-pannini-roi-order-result.md and adjacent JSON for exact
profile, queue timing, hashes, measurements, review and publication evidence.
No long-video or second GPU attempt was launched.
