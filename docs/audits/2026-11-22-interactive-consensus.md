# Interactive consensus cloud and ten-minute runtime estimate

Date:2026-11-22 ART. Input HEAD6c90850. Owner accepted consensus appearance and
requested actual3D inspection with freely movable camera, plus ten-minute cost.
Contract:docs/specs/FE-003-interactive-consensus.md, ready before implementation.
Proportional self-review by @agente_coordinador; no new AI subagent/model invocation.
No quota tool was available; no quota percentage is inferred.

## Result and data

Rust CLI gains --points-only: executes the SAME first-frame graph and median
consensus as the accepted comparison, then exports float32 positions/RGB/view IDs
without rendering raw videos. Source-camera units and orientation are retained.
Eight frame counts41296,41242,41208,41313,41289,41318,41277,41315 exactly match the
previous comparison's consensus coverage. Full frame metrics, graph scales and
fixed reference4.666006565093994 compare equal to its saved JSON. No per-frame
renormalization, source arrays modified, new inference, CUDA or weights.

Aggregate interchange FSWPC001:8-byte magic, u32 frame count,9f64 central basis
columns, f64 reference, then8blocks of f64 requested seconds/u32 count followed
by records x,y,z:f32 + RGB:u8 + source-view:u8. All fields little-endian.
Browser frame PCFRAME1:28-byte header(magic8,u32 count,f64 time,f64 reference),
then the same16-byte records. Times938..941.5 remain requests, not verified PTS.
Parser rejects invalid/truncated/trailing arrays and nonfinite/zero positions.
Actual first-frame model is binary PLY: source-camera xyz:f32/RGB:u8,15-byte
vertices after ASCII header,41296vertices. .bin transport suggests .ply download.

Flat bundle: index.html, viewer.js, pinned three.min.js/OrbitControls.js,
eightframe-NNN.bin, model-938.bin, manifest.json. Total around6.55MB plusmanifest;
each registered asset below0.7MiB. Manifest final SHA256:
68251fe0b18209541c6aeb75987183fc00cdebcfcec4fc0a1c1fe9ce4a87cfb4.
All local resources, no CDN,data URI, external fetch or model upload. Pinned
Three/Orbit hashes are reused from scene3d_page.VENDOR, with no new dependencies.
JS only converts camera axes/display units, renders points and controls camera;
reconstruction remains solely in Rust. It retains one geometry, verifies each
fetched cloud hash/header, preserves camera pose through time and handles errors.

## Measured cost and extrapolation

Recorded CPU nine-view inference totals per source frame:
162.9,150.9,148.6,169.5,153.4,218.2,156.1,149.0seconds. Mean163.575s.
Ten minutes at2geometry fps=1200frames:196290s=54.525h inference alone;
at1fps=27.2625h. This is a linear extrapolation from eight frames, not an executed
ten-minute job, completion promise or GPU estimate. Decode/model-load/fusion/
export costs are excluded. The earlier11.7s comparison reused saved inference.
Actual current Rust points export:0.615s for all eight existing frames. Source
JSON hashes, per-frame timing totals and calculations are retained in manifest.
Do not extrapolate this export time as full reconstruction time.

Nexo confirms only old Pannini GPU profiles, no MoGe/UniK3D profile and no
profile-specific checkout selector. No direct CUDA or dirty-root bypass. GPU
duration remains unmeasured and needs a separately admitted bounded pilot.

## Verification

Rust1.94.1,edition2021,std-only: unit binary5passed; release compiles with the
existing unused test-helper warning. Commands:
```
rustc --edition=2021 -O --test experiments/ray_sweep_engine.rs -o <task-tmp>/engine-tests
<task-tmp>/engine-tests
rustc --edition=2021 -O experiments/ray_sweep_engine.rs -o <task-tmp>/engine
<task-tmp>/engine <previous-task-tmp>/run-01/input.bin <task-tmp>/export --points-only
.venv/bin/python -B -m unittest discover -s experiments -p test_consensus_page.py -v
RAY_SWEEP_ENGINE=<task-tmp>/engine .venv/bin/python -B -m unittest discover -s experiments -p test_optical_sweep.py -v
```
Python3cloud/PLY/runtime tests and4comparison tests passed. Existing synthetic
sphere fixture now also executes points-only mode and checks correct recovered
radii/colors/counts and absence of raw video intermediates. Reader fixtures
check truncation/trailing data/count/nonfinite rejection and exact PLY bytes.
The default video path is still exercised by the existing synthetic test.

Real Chromium156.0.8078.79, launched directly with all profile/cache/log files
under task TMP, SwiftShader software WebGL (no server NVIDIA work). CDP regression:
```
node experiments/check_consensus_viewer.mjs \
  /snap/chromium/current/usr/lib/chromium-browser/chrome \
  http://127.0.0.1:8872/index.html <task-tmp>/browser-scaled
```
Passed actual orbit/pan drags, wheel zoom, temporal pose retention tolerance1e-10,
playback, size control, all eight clouds, reset, one resident geometry, no JS
exceptions. Initial exact-float assertion failed only by~1e-15 after OrbitControls
updates; the check was corrected to numerical tolerance. After viewport sizing,
the full browser regression passed again. Node syntax passed. Screenshot inspected
by agent; owner acceptance of the interactive presentation remains pending.
One resident geometry means point attributes around1MB, not total browser memory.
32MiB data-RAM target excludes base browser/Three/WebGL and is not measured RSS.

IO snapshot:Rust write_bytes5292032,syscw3,0.615s. Buffered8MiB output closed once,
no per-point flush/open/fsync; about5.3MB scratch versus the previous242MB raw
video writes. All temporaries under~/home.codex/tmp/consensus-interactive-20261122;
outputs in configured external storage. Original cached input hash preserved.

## Local delivery and Nexo review

Local bundle:outputs/scene3d-37434351/consensus-interactive-20261122/.
Project-only preview:http://127.0.0.1:8872/index.html .
Nexo was asked to group it under Fútbol, preserving existing reports. Its current
static media policy required explicitly opted-in scripts/bin and exact CSP
resources; group activation remains separate from CPU geometry export.
Independent review of Nexo's isolated patch2d62450 was performed by this session
(not its implementation author), without inspecting Nexo's tree/credentials.
Exact patch SHA2562c38921ecaeb905d51683856e969b976f3dd3a37773e957ec0656bf32042e7be;
no blocking finding within that patch and this fixed bundle. Receipt/review in
~/home.codex/tmp/nexo-interactive-review-20261122/. Report explicitly limits the
review: no full security/vulnerability audit or independent rerun of Nexo's24tests.
Nexo retains activation/auth/TLS/CSP/resource checks; no inference was requested.

## Confirmed portal delivery

Nexo owner thread01a154cf-0aa6-7b30-837c-c77a0cb040db confirmed at18:11ART:
https://192.168.1.99:8870/media/futbol-consensus-interactive-20261122/index.html .
Listed under Fútbol at https://192.168.1.99:8870/reports . Nexo commit5523373.
Nexo reports final manifest hash matched,13GET200/hash/exact-CSP checks, validated
TLS CA/hostname, anonymous401, unregistered/manifest404, POST405, binary206 and
PLY present; static report CSP preserved. Only the new group opted in and
project-files.service restarted. These deployment checks are attributed to Nexo;
Chrome was tested by this project on loopback, not repeated on the authenticated
portal. Independent review preserved by Nexo at
evidence/futbol-interactive-review-20261122.md. Owner visual acceptance remains pending.

## Owner quality feedback,18:30ART

The owner finds the apparent voxels too large for a useful3D reconstruction and
asks whether upscaling preceded inference. Answer from pipeline evidence: no.
The reused MoGe views are518x388; the consensus uses a256x256source-ray grid and
about41300valid points across the wide scene. The browser draws point sprites,
not a volumetric voxel model. Default size4 is multiplied by viewport width/432:
at1250CSSpx this is about11.57CSSpx per sprite. This coarse sampling plus large
display footprint contributes directly to the blocky appearance; it is not solely
a neural-depth limitation. Shrinking sprites exposes gaps rather than recovering
missing detail. Larger sampling alone would reuse the same depth estimates.

The owner suggests slightly rotating replay videos as a possible use. Record this
as a candidate, not approval of3D shape or replay quality. Previous acceptance of
consensus appearance concerned the rendered comparison, not the interactive model.
No new neural model, upscaling, denser reconstruction, GPU run or media publication
was performed for this feedback; existing source/export files remain unchanged.
