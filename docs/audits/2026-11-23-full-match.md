# Complete fifteen-minute photo-surface export

Owner request: complete20:15–20:30 window, preserve visible players after the
three-second pilot erased bodies, up to1GB, GPU execution and measured cost.
Specification:FE-005-full-fifteen-minute-visible-players. Source match37434351,
original recording20:00, source[900,1800). Source SHA and code/runtime/output
hashes are in2026-11-23-full-match-metrics.json. Original media untouched.

GPU detection completed through Nexo's dispatcher atff54a19. Existing football
weights75b09c…7fffaf, three1024x768calibrated views,2Hz:1800instants/5400views,
222.634855s worker,206.464950s inference,1809707008B peakRSS,796MiB observed
processVRAM,568193536B Torchallocated/696254464B reserved,8.144964Wh sampled
board energy. Energy is not whole-machine or monetary cost. Nexo073b725 records
the completed receipt and temporaryHigh3.25 restoration to2/4/1, empty scope.
The first1.4GiB detector failed; its receipt remains separate and unreset.

No additional neural depth or Real-ESRGAN pass was used for this full window.
The CPU Rust renderer places opaque visible RGB surfaces at estimated feet,
with a small8cm camera translation, Pannini160degrees and photographic fallback
for unknown/untracked people. This preserves appearance, not closed human bodies.
Goals are static geometric parameters and source appearance; ball candidates
remain unvalidated, with no verified flight heights, score or personal identity.
Shadows remain in source appearance; shadow removal is not claimed.

The first CPU export stalled; the independent pipe correction/evidence is in
2026-11-23-full-export-pipe.md. Corrected actual500frame validation completed,
followed by a new full output directory, without another CUDA inference.

Complete export at revision2c73ff2:22488native frames, sourcePTS900.04..1799.99,
presentation900.000000s,960x540H264 and original-window AAC audio. All inventoried
selected native packets/frames were checked against decoded PTS; no selected
frame was omitted. Global CFR normalization is explicit; original timestamps and
presentation mapping remain in timeline.jsonl.gz. This is not a claim of verified
physical timing or source-camera continuity outside the selected window.

Renderer692.166231s; export731.425920s including encoders/mux/archive and final
frame-count verification. Successful GPU+export stages sum954.060775s (~15.90min),
excluding queue, development, failed attempts and later report/browser checks.
Python peakRSS423186432B; sampled sum across exporter/render/codec children peaked
757829632B,3s sampling begun after startup, shared pages may count twice and short
peaks/children may be missed. Per-process IO counters include IPC and reaped-child
accounting; do not sum them as unique device writes. Encoders stream rawRGB pipes,
not a full-match rawRGB disk file. Motion logs flush every3s; pipe flush is separate.

Final local package436381359B:
- Viewing MP4274905979B.
- Appearance texture MP4146524093B.
- Actor motion JSONgzip14492850B; timeline gzip256678B.
- Background JPEG196618B; calibration/scene JSON5141B.

No dense background-depth archive is retained in this representation. Actor data
has generic short-term IDs and1..26modeled candidates per frame; those are model
candidates/duplicates, not verified counts of players. Every frame has at least
one modeled candidate, which is not a detection-accuracy result.

Coordinator inspected nine paired original-Pannini/rendered images at presentation
0/120/240/360/450/540/660/780/899s. Visible figures remain in these samples; this
is not exhaustive motion/occlusion/identity verification. The sheet and exact
source mappings are under approved temporary storage, hash preserved in metrics.

Implementation review: report rejects test/partial windows before writing,
verifies frozen hashes/timeline, texture count/duration, full video/audio decode,
then prepares static HTML/threeJPEGs/completeMP4. Browser full mode requires900s,
real playback and middle/end seeks. Nexo's independent large-MP4 feature review
is recorded in the specification register; publication is per-file/name/bytes/SHA,
readonly0400, unchanged auth/TLS/CSP/roots, no raw geometry exposure.

At02:44 full checks passed: appearance22488frames/900s, main video/audio complete
FFmpeg decode without errors, source/presentation timeline22488ordered rows, all
package hashes unchanged. Static report bundle has five files275088379B; manifest
5fae40c398a514c070c2bc862288d678ef31279104117ecfbf8e58e7142873a5.

Browser trials preserved: initial arbitrary50ms container-duration tolerance
failed because copied8kHzAAC extends the container64ms beyond the exact900s video.
ffprobe measured128ms AAC packets; revised browser condition allows at most one
packet while independent video frame-count/duration checks remain exact. Initial
SimpleHTTP preview did not support seeks; a loopback-only allowlisted byte-range
preview was used. A temporary range regex was corrected before the successful
trial; none of these harness changes modified the frozen product bundle.

Final Chromium run at02:46 passed: H264960x540/container900.064s,38presented frames
over1.502858s after warmup,zero dropped frames in that interval, no JS/video errors;
seek120/450/780/899s readyState4. Screenshot inspected: rendered video and native
controls visible at14:59. Test evidence remains in approved tmp/football-full-
20261123/full-browser-ranges-final; machine result copied into compact metrics.
Manifest hash and MP40400/274905979B revalidated after this run. Bundle declared
immutable to Nexo for grouped publication. This is not human visual acceptance.

Checks:14Rust unit tests passed, actual500frame pipe regression completed, report
guard rejected partial20s input before creating output, Python AST/Node syntax and
git diff whitespace checks passed. Full export/report/browser exercised real media.
No unrelated application suite or extra model/reviewer agent was launched.

Publication is still pending the Nexo transport checks at02:46; no raw geometry,
appearance texture, credentials or model weights are included in the public bundle.

At02:50 Nexo confirmed publication, commit676f7e4:
https://192.168.1.99:8870/media/futbol-full-match-20261123/index.html
Direct completeMP4:
https://192.168.1.99:8870/media/futbol-full-match-20261123/match-2015-2030.mp4
Grouped under Fútbol at https://192.168.1.99:8870/reports.

Nexo evidence/futbol-full-match-publication-20261123.json reports five200/hash/MIME,
full274905979B streaming response with matching906358e5…96afSHA, localHEAD0.1844s
and fullGET0.5300s, exact beginning/middle/end206ranges, invalid416, anonymous401,
manifest/geometry404,POST405,TLSCA+hostname and originalCSP. Only viewer restart;
RAM2/4/1 unchanged, no extraGPU. These transport checks are attributed to Nexo,
not independently rerun by this coordinator. Root's Chrome evidence is separate.
Frozen bundle remained unchanged. Human visual acceptance remains pending.
