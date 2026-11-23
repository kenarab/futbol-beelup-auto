# Photographic background and sparse actors: bounded video evidence

Owner2026-11-23 rejects dense52GB storage and asks about1%(target500MB), then
directs photos for background adjusted to angle,3D only for players/ball/goals.
FE-004 supersedes full-frame background-depth archival as production direction.
No full dense campaign was launched. Existing source and diagnostic evidence kept.

Input: match37434351, source1500.0s GPU geometry/calibration,75native frames.
The first frame exactly matches the prepared GPU PNG. Output3.17s retains native
PTS1500.0..1503.13 and a0.2s timestamp jump already present in source; this is not
proof that source images were missing. H264 exports preserve all75selected frames.
Phase is after reported kickoff1080, but this is not a manually verified highlight.

Representation: inpainted median photograph, orientation/ground-plane photo warp;
no stored background3D/depth. Ten visible actor surfaces anchored at annotated feet,
at most15cm existing neural relief on upright planes; image correspondence moves
surfaces, not75new neural depth measurements. Goals are procedural2.5x2m rods from
the existing approximate metric calibration. Ball positions are image candidates
with assumed ground-near height0.11m; no flight-height/detection-accuracy claim.
Original photographs retained. Inpainting is a synthesized viewing layer.

Final experiment:~/home.codex/experimentos/futbol-beelup-auto/photo-actors-final-20261123/.
Package contains actors.bin.gz, background.jpg, scene.json and preview.mp4. Total
947295B; actors359235B raw/257598B gzip; preview487588B.669vertices/949triangles,
per-player counts102/80/77/63/36/42/29/54/98/88. Max per-coordinate quantization
error0.000156684m; physical error unmeasured. Gzip actor roundtrip byte-identical.
75frames, ball candidate visible73; this is availability, not correctness.

Measured CPU wall7.6046826s, renderer4.0534867s, peak RSS544096256B. Existing GPU
1500s reconstruction reused; no additional inference, profile, CUDA or quota change.
Source/Rust binary and relevant code hashes, native PTS/calibration/annotations,
output hashes/bytes and IO counters are in adjacent photo-actors-summary.json.
Compiler rustc1.94.1(e408947bf2026-03-25). A cfg(test) Pannini property was added
after this render; functional renderer source remained unchanged.

Nominal900s/25fps projection:223757909B, photo/scene fixed once and actor/video
payload scaled to22500frames. Only3.17s sampled; recurrent neural anchors, long-term
tracking/topology/bitrate and full package budget are unvalidated. No500MB full-
duration guarantee. Diagnostic camera/NN arrays are not part of production format.

Trials preserved, each justified by a concrete issue: initial strict PTS guard
rejected real0.2s timestamp irregularity; second trial erased black kits by hue
filter and ball was found3/75; hue rejection removed, ball association improved;
far two actor masks needed analyst polygons, and body-plane/limited-relief model
replaced unstable unconstrained distant depths. Final trial represents all ten.
These fixes do not establish automatic foreground/lighting reconstruction.

Checks:12Rust unit tests passed, including quantization/wrapping deltas, palette,
Pannini vertical-line property and existing ray/scale/shadow/replay checks. Three
hybrid-codec tests passed: valid motion/ownership, cross-player triangles, truncated/
trailing input, invalid timestamps/ball flags. Real codec validated all75frames,
669vertices/949faces, correct player ownership and finites after decoding. Both
MP4passed ffprobe counts/duration and complete FFmpeg decode. Browser pair mode
decoded both and presented37frames over1.5028s after warm-up, zero drops during
that interval; six startup drops observed. No JavaScript exceptions. No claim of
zero startup drops or physical/segmentation accuracy. All temp/cache paths follow
the user policy; raw intermediates stay on the experiment disk.

Exact CLI: experiments/photo_actor_pilot.py with explicit --video/--inputs/
--archive/--fit/--engine/--output; tool receipt preserves values. Verification:
rustc --edition2021 --test experiments/ray_sweep_engine.rs;
.venv/bin/python -B -m unittest discover -s experiments -p test_hybrid_codec.py -v;
node experiments/check_consensus_viewer.mjs BROWSER LOOPBACK NEW_SCRATCH pair.

Report source:~/home.codex/experimentos/futbol-beelup-auto/photo-actors-report-20261123/, manifest
1229592c5314238e06c55440f8f5fc763fbdb3dac86f52949a44dd2d7ee927a1,
five files922546B. Chromium source evidence in
~/home.codex/tmp/gpu-scene3d-20261122/photo-report-browser-20261123/.
Nexo published curated byte-identical static copy under existing data media root:
https://192.168.1.99:8870/media/futbol-photo-actors-20261123/index.html
Fútbol index:https://192.168.1.99:8870/reports. Nexo commit770f64a reports five
GET200/hash/MIME, MP4ranges206, TLS CA+hostname/CSP/nosniff/auth checks, anonymous401,
manifest/geometry404, POST405 and earlier reports200. Only viewer service restart;
no GPU/quota changes. Transport checks attributed to Nexo; human acceptance pending.

Coordinator review: bounded size/motion/archive demonstration satisfies this slice;
production geometry/identity/ball/shadow claims and the full900s remain unresolved.
