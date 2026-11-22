# Fluid gameplay demonstration

Date:2026-11-22 ART. Input HEADdbccf06. Owner requested continued experiments
until a useful demonstration, accepting pixelated videogame appearance and less
person detail. Contract:docs/specs/FE-003-fluid-gameplay.md, written before coding.
Proportional local review; no new AI agent, neural inference, model download,
upscaling, server NVIDIA work or complete-match processing. Existing unrelated
work remains untouched. No quota tool available; no percentage inferred.

## What changed

The new replay uses100real source RGB frames, not eight held-color point clouds.
Eight existing MoGe consensus surfaces remain sparse depth references. Current
color updates each output frame; range is either interpolated at fixed source
rays or warped current-to-key by OpenCV DIS before interpolation. These are
estimated intermediate depths, not independently recovered25fps geometry.

Existing Rust camera math is shared with ray_sweep_engine through ray_replay.rs.
The CLI --replay INPUT OUT optionally accepts --raised. It recovers the256square
range grids from the saved source-camera cloud with unique ray checks, samples
on512square rays and renders perspective-correct colored triangles/z-buffer.
Triangles across range jumps>15% or giant projected cells>32px are discarded.
The reference view uses the source center, without depth-based translation.
No per-frame model-scale normalization or hidden-surface/body recovery.

Python is the FFmpeg/OpenCV/API/container/report adapter. DIS current-to-key flow
uses256square grayscale, PRESET_MEDIUM. Reliability is a local heuristic:
photometric error<30gray levels and displacement<48pixels; not an accuracy or
occlusion measurement. Existing flow bytes are reused for the second trial after
checking identical source/temporal headers. Rendering720x540, output25fps/4s.
The display is reduced360x270 then enlarged with nearest sampling, retaining
each real frame. No identity labels; no verified anonymization claim.

## Source timing resolved by exact image matching

FFmpeg copyts/showinfo exposes integer PTS with1/90000time base. All100source RGB
frames have different SHA256. First938.003s,last941.964s; native cadence27..51ms,
maximum drift21ms against a uniform25fps schedule. All100frames remain in order;
output regularizes timing to25fps, it does not preserve the input cadence exactly.
Two early capture checks wrongly assumed constant/sub-millisecond cadence and
stopped before rendering. After inspecting exact PTS, the check now rejects
reorder,>=80ms gap or>25ms drift; a jitter/missing-frame fixture covers the choice.
This checks the selected clip, not completeness of the entire archive.

Matching the saved518x388central input image against rectified native frames gives
RGB mean absolute error0 for all eight keys. Requested938,938.5,939,939.5,940,
940.5,941,941.5 map to native indices0,13,25,38,50,63,75,88 and actual PTS
938.003,938.534,939.013,939.534,940.004,940.534,941.004,941.534. Interpolation uses
these actual matches. This adds timing evidence for the legacy keys without
silently rewriting their original requested-time metadata or past reports.

## Trials and selection

Trial1: small camera lateral+/-0.04reference/vertical+/-0.01,32-step RGB palette.
Completed32.264s including decode/flow/three renders/encoding. Rust19.144s.
All three clips100frames; no identical adjacent decoded frame. Pixel coverage
minimum99.86%(fixed) /99.85%(flow), not a geometry accuracy measure. Contact
samples show conspicuous color bands across the pitch, so this is an alternative.

Trial2: raised camera lateral+/-0.10, up0.10, back0.08reference (norm<=0.17),
natural source color, same sparse depths and reused flow. Completed26.108s;
Rust16.763s. Coverage min99.80%(fixed)/99.78%(flow), again just rendered pixels.
In sampled silhouettes, flow produces some missing/distorted pixels; the fixed-ray
interpolation is selected as the primary demonstrator, not declared more accurate.

Trial3: OpenCV stylization(sigma_s40,sigma_r0.25) applied to every already-rendered
trial2fixed frame, then the same pixel display. No extra geometry/flow/depth run;
pipe bytes to FFmpeg rather than write another raw video set. Styling, comparison
encode and six full checks took29.822s. This is an optional drawing-like finish;
outlines can flicker, and owner perceptual acceptance remains pending.

Static report includes principal, drawing finish, synchronized fixed/flow hstack,
source-center reference and first palette alternative. Six full MP4 files plus
two JPEGs/HTML:9registered assets,3,102,045bytes, each<8MiB. Manifest SHA256
7d83ddf39fd84b29ef0d2b1bc68d8abb0be30c98e12461c1e88fdf9c2a20c7f3.
No JS/CDN/data URIs or external view-time resources. Model/shape precision,
score, player identity and ball tracking are not established by this demonstration.

## Checks and resource limits

Rust1.94.1 std-only:7unit tests passed (five existing camera/graph fixtures and
new flow-direction/range blending and triangle occlusion/discontinuity fixtures).
Python source timing tests:3passed, including fractional requested-vs-actual key
brackets and accepted cadence jitter versus rejected missing-frame gaps.
Node syntax passed. Real source pipeline, both renderer variants, input bounds,
unique key-grid recovery and complete raw output sizes passed.

Each of six final videos passed ffprobe count100,duration4,fps25 and full FFmpeg
decode. Contact strips sampled0,33,66,99 in source/fixed/flow variants; agent also
inspected the styled poster and browser screenshot. That is not full human quality
acceptance. Browser Chromium156/SwiftShader loopback playback: metadata for five
visible video elements valid; final stabilized sample38presented frames over
1.5031seconds,0discarded during that interval, no JS exceptions. Four cumulative
startup drops remained outside the measured interval. Initial browser check used
cumulative counters; it was corrected to actual presented-frame deltas after
warmup, not represented as a zero-drop entire session.

Commands, input/output hashes, exact source matches and browser record are in the
JSON evidence. Reproduce with experiments/fluid_replay.py explicit paths and
--camera raised --palette natural --reuse-flow <trial1-input.bin>, followed by
experiments/fluid_report.py. Browser command is existing check_consensus_viewer.mjs
with BROWSER LOOPBACK_URL NEW_SCRATCH video; default3D mode remains available.

Each completed replay input about241MB, three raw outputs349.92MB; scratch below
1GiB PER RUN, not total retained across trials. Rust measured349954048write_bytes,
49syscw in trial1;350027776write_bytes,49syscw in trial2.8MiB buffers and3s/close
flush, no per-vertex open/flush/fsync. This reduces small calls, not SSD bytes;
this prototype still writes raw render intermediates and must not scale silently
to full matches. Styling uses a pipe. RAM-data budget estimated<1GiB, no measured
peak RSS claim. TMP/TMPDIR/TEMP all~/home.codex/tmp; outputs under configured data
root. Originals and existing comparisons are preserved.

Primary API sources: OpenCV DIS/DenseOpticalFlow official4.x docs retrieved
2026-11-22 redirected to4.13.0; installed4.14.0 API docstring and actual calls
checked. The version difference is explicit, not a blanket compatibility claim.

## Delivery

Local preview:http://127.0.0.1:8873/index.html . Nexo owner confirmed at19:18ART:
https://192.168.1.99:8870/media/futbol-fluid-gameplay-20261122/index.html ,
under Fútbol at https://192.168.1.99:8870/reports . Commit153bdd7 in Nexo.
Nexo reports9GET200/hash/MIME/original-CSP checks, TLS CA/hostname, anonymous401,
manifest404, POST405, six range206 and earlier reports200;24media/viewer tests.
Evidence:evidence/futbol-fluid-publication-20261122.json and
specs/project-file-browser/football-fluid-gameplay-2026-11-22.md in Nexo.
These deployment checks are attributed to Nexo, not independently repeated here.
Only project-files.service restarted; no new GPU profile, inference or quota change.
