# Version 2 moving Pannini result

U21; spec docs/specs/pannini-roi-video-pilot.md, prepared before implementation.
Frozen tracked-clean input8e80c88e0bd995817226694ab8e5d46d51747694 remained exact
until terminal; untracked Nexo notice preserved. Nexo registered reviewed profile
futbol-pannini-roi-video-v1 inb854a34. Adjacent JSON records exact fingerprint,
queue timestamps, input/output hashes, source PTS and MP4 validation.

One official submit, request futbol-beelup-auto:pannini-roi-video-20261025-v1.
Queue completed exit0, no retry. Wait2.573s; admission-to-terminal119.728s;
worker115.893665s. Selected150 source frames, three50-frame clips; actual PTS
900.480–902.440,1200.640–1202.601,1470.647–1472.588. Original VFR mapping
retained; six silent viewing exports each25fps/2seconds. No duplicated frames
on source extraction. Source date14 September2026; approximate recording clock
20:20/20:25/20:29:30 is not a verified kickoff annotation.

Mean Pannini tile geometry+x2plus inference/transfer/stitch0.639162s/frame;
model load0.478178s. GPU RTX3060 CUDA0, model FP16, geometry FP32 bicubic.
CPU computes maps, reads PNG, assembles and encodes H264 libx264 CRF16 with two
threads per encoder. Native2x/global256/context32 and fixed ROI preserved from
prior still pilot. Main-process peak RSS1330076KiB excludes FFmpeg children;
CUDA allocator allocated244577280B/reserved505413632B excludes other context/
driver allocations. These counters do not measure whole-scope peak resources.
No extrapolated full-match runtime, stable temporal detail or event accuracy.

CPU preflight and four worker regressions passed before submit (preparation
record). Report generator corrected only after terminal in768d9e4: exact names
and unique three clips, six verified MP4s; two report regressions PASS0.001s.
Executed build_pannini_video_report.py with explicit completed --run and new
external --output. Six ffprobe format/count/rate/duration checks PASS; separate
full decoding -count_frames verified50 frames in every MP4. Eighteen original
outputs match worker hashes; three aligned first/last detail panels plus HTML
create22 publication files under8MiB each. Original videos/weights untouched.

Visual inspection of three lossless detail panels shows sharpened edges, with
soft source detail and motion blur still present. Fixed crops may lose players
as they move. No quantitative temporal-quality validation or true high-resolution
ground truth. User validation of moving comparisons remains pending. The report
links both MP4 viewing exports and PNG results before H264 compression.

Independent Codex gpt-6-astra review found no blockers in the actual report,
22 assets/hashes/limits,18 original/copied outputs, six probes/full-decode records,
metrics/PTS and own Nexo registry diff. Other groups preserved; reviewer did not
claim moving playback or visual acceptance. Existing viewer code/tests unchanged.

Published 2026-10-25T23:15:50-0300, Nexo commitf0bad5e. One coordinated
project-files.service restart. Authenticated HTTPS root/overview/catalog200,
22 exact file hashes200, six MP4 byte ranges206, anonymous401, unknown404,
prior Pannini result200 and existing artifact200. Pinned certificate checked;
credentials private. Exact verification embedded in adjacent JSON. Publication
does not start another GPU job. Owner visual acceptance remains pending.
URL: https://192.168.1.99:8870/media/futbol-pannini-roi-video/report.html.
