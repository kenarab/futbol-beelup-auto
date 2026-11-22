# Four-second optical sweep comparison

Date:2026-11-22. Input code HEAD:231b8ba (local tracked changes preserved).
Authority: owner's request to move the camera and exploit fisheye coverage,
following the request for two/three temporal alternatives rather than a still.
Contract: docs/specs/FE-003-optical-sweep-comparison.md. Machine evidence is English.

## Delivered behavior

Three techniques share the SAME saved MoGe2 ViT-L model outputs: central-only,
nine-view valid-axis ownership, nine-view first-frame log-scale graph with median
radial consensus. One calibrated original ray produces at most one surface point
per technique. No new weights, installation, inference, CUDA, private upload or
hosted publication. Rust owns projection, fusion and rendering; Python is the
NPZ/interchange/FFmpeg/report adapter. This is a bounded experiment, not a general
reconstruction platform or an implementation of360MonoDepth.

Eight source requests938,938.5,...941.5 span[938,942), geometry2fps. Both output
MP4s contain96frames at24fps,1296x324, four seconds: three432x324panels on the
same camera path. A rotation sweeps yaw-40..+40deg with pitch+/-15deg; a translated
inspection moves laterally+/-0.22times the fixed first-central median range,
backs off0.12times that range and looks at the reference axis point. The units
are inherited model units, not meters. All point splats are four pixels wide.

First-frame common-grid coverage:14706/49510central directions(29.703%),
41296/49510sweep directions(83.409%), ratio2.8081. Later source requests have
14639..14699central and41208..41318sweep samples. Coverage is a source-ray-grid
measure, not image area, solid-angle fraction, accuracy or recovered occlusion.
The graph has29overlap edges; fixed multiplicative scales range0.9401..1.1360.
Consensus median absolute log residual is0.0304..0.0405 over the sequence; this
is internal disagreement after alignment, not external depth error.

The optical rotation has the same ideal ownership/consensus projection: they
share directions and RGB, and distance cancels at the original camera center.
Finite splats/z-buffer collisions still differ:1.057% of sampled body pixels
exceed10RGB levels there, versus6.237% in translated inspection. This is a
render-difference diagnostic, not accuracy. Translation exposes geometry differences. No winner is
declared. Four optical video samples and the middle inspection sample were
visually inspected by the agent; corners/extra players are visible in the sweep
columns. Coarse sampling holes and depth artifacts remain visible. Browser
playback and owner visual acceptance have not been observed.

## Execution and checks

Rust compiler:rustc1.94.1(e408947bf2026-03-25), edition2021,std-only.
`rustc --edition=2021 -O --test experiments/ray_sweep_engine.rs -o <task-tmp>/ray-sweep-tests`
then the test binary:5passed. Fixtures cover calibrated ray round trip, known
scale recovery, disconnected graph rejection, invalid/edge samples and camera
basis geometry. Release build emits an unused test-helper warning only.

`RAY_SWEEP_ENGINE=<task-tmp>/ray-sweep-engine .venv/bin/python -B -m unittest discover -s experiments -p test_optical_sweep.py -v`:
4passed, including an eight-frame synthetic sphere with known nine-view scales,
coverage/consensus consistency, output completeness, block overwrite rejection,
exact report HTTP serving and traversal/suffix rejection.

`.venv/bin/python -B -m unittest discover -s experiments -p test_match_viewer.py -v`:
8passed against the preserved working tree, including existing media/notes routes.
These dirty-tree tests do not certify unrelated changes. The committed viewer
slice contains only the narrow filename-regex change, separately checked below.
The two `test_optical_sweep.ReportRoute` tests also passed from an isolated
temporary snapshot of the staged viewer/adapter/tests, avoiding a dependency on
unrelated working-tree changes. Both staged and working-tree whitespace checks
passed. All staged paths were inspected explicitly before the atomic commit.

Real command, explicit CPU engine and existing inputs:
```
.venv/bin/python -B experiments/optical_sweep.py \
  --source /home/alephbet/home.codex/data/futbol-data/outputs/scene3d-37434351 \
  --lens experiments/configs/lens-cancha3.json \
  --scratch /home/alephbet/home.codex/tmp/scene3d-alternatives-20261122/run-01 \
  --engine /home/alephbet/home.codex/tmp/scene3d-alternatives-20261122/ray-sweep-engine \
  --output /home/alephbet/home.codex/data/futbol-data/outputs/scene3d-37434351/optical-sweep-20261122
```
Result: completed first attempt; Rust2.026s; packing/render/encoding11.658s.
This excludes prior model inference, compilation, research and report revisions.
Both previews passed ffprobe counted frames, dimensions, frame rate and4s duration,
then full FFmpeg decode. Codec:libx264,2threads,CRF18,yuv420p. Source NPZ/JSON/lens
hashes were unchanged after processing; manifest preserves exact input/output
hashes and encoder argv. Exact hashes, metrics and report HTTP evidence are in
the adjacent JSON. No actual decoded source PTS was verified in the legacy data.

Large interchange and raw RGB outputs use8MiB buffers, periodic3s flush or close,
few files, no per-ray opens/flush/fsync. Rust /proc/self/io measured after large
writes:write_bytes241893376,syscw33 in2.026s; writes are block-sized rather than
per row. This is about242MB of scratch writes, not an SSD-wear reduction claim
or a one-write-per-second result. Interchange adds about116MB. Real-run scratch
is below1GiB and durable output below0.5GiB. Temporary files stay exclusively
under~/home.codex/tmp; configured external data root holds final artifacts.

## Delivery and remaining limits

Autonomous report, embedded two MP4s and source-view JPEGs, no external resources:
`outputs/scene3d-37434351/cancha3d-938-942-barrido.html`.
Detail files: `outputs/scene3d-37434351/optical-sweep-20261122/`.
Verified localhost HTTP200, exact file hash and listing:
http://127.0.0.1:8871/media/scene3d/37434351/cancha3d-938-942-barrido.html .
Only the identified project loopback viewer was restarted; no Nexo service change.
Nexo received the local report path for portal grouping; subsequent confirmed
delivery is recorded below. The existing report and original arrays remain preserved.

UniK3D is a separate pending comparator. Nexo confirmed no profile-specific
checkout selector and a strict clean registered-root requirement; no global root,
project alias, stash or unrelated commit was used to bypass it. Existing per-view
per-frame model scale alignment is inherited. No temporal rigidity, metric/body
accuracy, segmentation, hidden-surface completion or score/identity claims.

## Subsequent local portal delivery

Nexo's owner thread01a154cf-0aa6-7b30-837c-c77a0cb040db confirmed delivery at
16:25ART on2026-11-22. Direct report:
https://192.168.1.99:8870/media/futbol-optical-sweep-20261122/report.html ;
grouped under Fútbol at https://192.168.1.99:8870/reports .
This project did not access Nexo credentials or modify its configuration.
Nexo extracted the embedded two MP4s/three JPEGs without re-encoding and changed
only references in a publication copy, retaining its strict CSP and our original.
Original HTML SHA256:a8e5c498f74beceeb0010ad2d1e2930a137d5c8179f6124f8f0ae08f37bf5735.
Published HTML SHA256:f6ef07768a0c5cf93851a2060a2b05e9ab7a325483adb0fb72e49159377a7f2a.
Nexo reported six files HTTP200/hash matches, video ranges206, unauthenticated401,
unregistered404, POST405, validated TLS hostname/CA and20tests. These are Nexo's
checks, not independently repeated by this project; browser playback remains
unobserved. Nexo evidence:specs/project-file-browser/football-optical-sweep-2026-11-22.md,
Nexo commitsf1834de+b356e50. Only its project-files.service restarted; no GPU or
change to this project's checkout/loopback viewer. No further acknowledgments requested.
