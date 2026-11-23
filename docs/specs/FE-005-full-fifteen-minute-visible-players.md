# Full fifteen-minute photographic-background export

Authority2026-11-23: owner accepts up to1000000000B, reports players erased in
the3s demo, explicitly asks to see the full15min at once. This supersedes the
500MB hard budget and the FE-004 disappearing/sparse-mask acceptance. Expected
400–800MB is an estimate, not a measured result. Target source[900,1800) of the
current demo match37434351, recording20:00, keeps the whole20:15–20:30 window.

Mandatory output: one complete900s viewing export plus sparse actor/motion data,
photo background, static goals, metadata and report, <=1GB derived total. No
another tiny sample as the deliverable. Originals/native timestamps preserved;
phases/goals/identities remain unverified. No foreground player may be silently
removed by hue, alpha confidence or missing neural depth. Prefer conservative
visible RGB support and flag uncertainty over erasing a player.

Detection phase: existing football-player-detection checkpoint, GPU only through
new Nexo profile, <=3600s/one attempt, estimated hostRAM1.4GiB/VRAM4096MiB pending
CPU baseline/review, unchangedHigh2/Max4/Swap1/headroom. Three calibrated80deg
views yaw-40/0/+40,1024x768, sampled at2Hz over900s. Preserve selected actual PTS,
raw view-space boxes/classes/confidence, code/runtime/weight/input hashes,
timing/RSS/VRAM/IO. No identity claim or silent model/quality fallback. Model
classes ball/goalkeeper/player/referee do not establish detection accuracy.

CPU/video/Rust stage: foreground silhouette/tracking initialized repeatedly from
detector observations, photographic background reprojection, separate3D actors/
goals/ball candidates, native timing or explicitly recorded presentation cadence.
Scene/actor projection/render/packing belongs in existing Rust CLI; Python remains
codec/OpenCV/model adapter. Conservative rectangular/photo-surface fallback must
keep source players visible when segmentation fails. Do not retain only a small
torso subset as FE-004 did. Low-detail3D is acceptable; vanished players are not.

Full campaign stays below existing one-job budgets. Stream decoded/rendered
frames to encoder, use bounded chunks/log buffers1–5s, no full-match raw-RGB files.
Store final artifacts on existing experiment disk with10GiB safety margin; hard
stop before1GBfinal overflow, explicit partial state on failure. Sampling is not
kernel resource enforcement. Scratch/output declarations correspond to actual
filesystems and retained data. No automatic retries or old-profile budget reset.

Checks before long inference: CPU-only model/runtime preflight and exact hashes;
guard authorized temporary config directories BEFORE importingUltralytics (its
automatic /tmp fallback is forbidden); existing geometry/codec regressions plus
real detector boxes/visibility sanity. Before delivery: full-duration frame/PTS/
decode checks, no omitted selected source interval, output<=1GB, player retention
review at regular timestamps and throughout representative plays, report actual
resource/time/size and remaining shadow/ball/3D accuracy limitations. Publish full
video/report under Fútbol through Nexo; source originals remain untouched.

Renderer decision: opaque RGB photo surfaces replace the erasing sparse-alpha
meshes. Untracked/uncertain source people stay visible in the photo layer. This
retains appearance rather than claiming every person has verified3D. Approximate
upright surfaces/grounded foot positions, not closed body volumes. The shared
appearance.mp4 stores photographic source frames; actors.jsonl.gz stores3D foot
positions/source boxes/tracks. No background depth archive. Main viewing export
uses Pannini160degrees and modest8cm camera translation. Goals are stored as
parametric3D metadata; ball candidates/flight heights remain unvalidated.

Every native source packet/frame in[900,1800) is inventoried and retained. Viewing
CFR is globally normalized to900s, with originalPTS/presentation mapping retained
in timeline.jsonl.gz; local source timestamp jitter is not silently labelled as
verified physical timing. Both appearance and viewing encoders stream RGB pipes,
not full raw-video files. ABR targets1300/2400kbps bound expected total around
400–800MB, with actual1GB check and final900s/frame-count verification.

Binary video IPC must flush each complete rendered frame before waiting for the
next input. Rust StdoutLock otherwise may retain a pixel suffix in its line
buffer and deadlock the request/reply stream. This is a pipe-only flush; disk
logs retain the existing three-second buffering. Validate beyond the observed
299-frame stall before continuing the full window; retain failed-run evidence.

Execution clarification: the initial1.4GiB RSS estimate failed and is preserved
in its receipt. Under the existing owner authorization, Nexo admitted a separate
one-attempt v2 profile with RAM2.25GiB and temporaryHigh3.25/Max4/Swap1, restoring
2/4/1 afterwards. Full detector completed1800samples/5400views; this establishes
coverage and resource feasibility, not class/ball accuracy. No further CUDA is
needed for the export/report stages.

Delivery report must reject any partial/test window, verify frozen export hashes,
all source/presentation timeline rows,900s/frame count, audio and full FFmpeg decode.
The browser must decode the single full movie, play it and seek to representative
middle/end positions including899s. Record measured resources, not only forecasts.
The report must distinguish CUDA detection from CPU rendering, approximate visible
surfaces from closed bodies, and preserved shadows from validated shadow removal.
No Real-ESRGAN or per-frame neural-depth inference is claimed for this full pass.

Nexo publication is limited to the frozen static report/three JPEGs and complete
MP4. Large-MP4 streaming has an isolated independent review, exact per-file bytes/
SHA and750000000B ceiling,0400 curated copy, unchanged general8MiB/auth/TLS/CSP/
roots. Keep raw3D/timeline/appearance archives local. Source originals unchanged.

Measured audio detail: copied8kHzAAC packets are128ms; video track is exactly900s,
audio/container900.064s. Browser duration may include this64ms audio tail. Require
video900s and frame count separately, then allow container padding up to one
measuredAAC packet, rather than re-encoding/truncating original audio to satisfy
an arbitrary50ms browser tolerance. Local seek checks require byte-range serving.
