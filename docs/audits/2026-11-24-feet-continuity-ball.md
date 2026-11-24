# Feet, temporal continuity and ball: critical12second comparison

Source requirement: owner's2026-11-23 feedback23:48/23:49ART: feet missing,
rigid/vanishing people, ball invisible; asks for temporal averaging and whether
the reviewer catches these failures. The existing independently invoked critic
continued its explicit task; no new agent/model/provider launched or substituted.

## Root causes and changes

`ray_standing.rs` clipped at ankle+4rows in a64x128mask, restricted lower body
to a9pixel leg tube and clipped to pose-box+5%. Feet extend beyond ankles.
The patch permits compact observed shoe pixels near ankles, ankle+8bottom and
an extra bottom margin. It does not invent missing input pixels. Source/raw/
before/after comparisons at450 and780s contain14matched regions;13have raw
shoe-region pixels and now retain them, one has none. Independent visual review
confirms recovered endings in some white/black players, but coarse green bases,
omissions and a half-body remain. Pixel retention is not foot ground truth.

Original tracking remembered only the previous5Hzframe. New RustCLI associates
with bounded motion memory, marks short gap/partial-body proposals and averages
existing positions over three samples. Never fills long gaps or blindly adds
tracks at ambiguous crossings. Dedicated crossing regression prevents turning
two observed players into four while reconnecting fragmented IDs. A second
source-image overlap gate rejects propagated recrops over observed ones.

OpenCVCPUadapter supplies512square bidirectional flow; forward/backward error
threshold.8pixels. Proposed surfaces require>=80%consistent foreground control
points. Current RGB/UV and masks stay paired.45next-node positions encode visible
nonrigid image motion; the browser interpolates them. The resulting2.5Dsurface
still has incorrect/omitted parts, not recovered complete human anatomy.

The ball was absent from the viewer implementation. Existing detector has44696
class0candidates in1800frames, often static markings/lights, not a trajectory.
The bounded experiment starts from two source-checked points450/450.2s and
tracks local moving white components. Six later centers match the contrasted
source sequence450.4..451.4; centroid rounding agreement is not subpixel truth.
Initial24candidates included a leg/boot at453.6/454s, discovered by the critic.
Those failed data/metrics are preserved. Public marker is restricted to8source-
checked frames450..451.4; unverified intervals are hidden. Marker world position
uses a ground-plane proxy, not estimated height or a validated general detector.

## Inputs, bounds and reproducibility

Git base3115ee9 (foreign worktree edits preserved). Authorized origin fetch on
2026-11-24~00:01ART exited0; no pull/merge/reset. No quota-reading tool available;
no invented quota percentages or paid-balance use. Allnewprocessing CPU; previous
CUDAreceipts and quotas unchanged. No weights/models downloaded or environments
modified. Existing Three/Orbit r128vendors/hashes reused withoutCDN.

Original full observations SHA
c701265f12b97493c632927c558ae9f5888582b36ca05d6e7659dffda912fa43,
experiments/futbol-beelup-auto/standing-900s-20261123/observations-run-02.
Raw formatUPRAW001:28byteheader+JSONmetadata, then24byteframe header and
1256byteobservation records. Extract samples2248..2252/3898..3902 for feet;
samples2220..2279 for the pilot. Retain original record bytes/metadata and
change only header count. Allselected source indices/PTS remain in outputs.
Source lens/camera config standing-900s-20261123/export-run-02/config.bin;
scene full-37434351-20261123/complete-export-v2/package/scene.json.
RGB appearance-keys.mp4 has the same4500source sample indices at5Hz; clip
accurately seeks444s and exports60frames/12s. Actual sourcePTS is separate from
the derived5Hzclock and nominal20:22:24–20:22:36 labels.

New experiment root: home.codex/experimentos/futbol-beelup-auto/continuity-20261123.
External media/experiment data never committed. Temporary binaries/browser
profiles/logs remain home.codex/tmp. Experiment-disk reserve10GiB checked.
Bounded stages<=600s/2.25GiB; actual flow parentRSS506540032B,9.7374s CPU;
sample extraction/geometry0.4015s, association0.0053s, packaging2.649s.
Dense flow stays inRAM; files buffered and closed by block, no per-rowfsync.
Per-processIO retained in stage metrics; Python parentRSS/IO are not whole-PC
energy/cost. Original GPU inference not rerun for these changes.

Core commands (paths explicit in JSONevidence):
`engine --standing-probe CONFIG NEW_OBS_DIR` with subset bytes onstdin;
`engine --continuity OBS_DIR NEW_ASSOC_DIR`;
`standing_flow_adapter.py --input ASSOC --video KEYS --output NEW_FLOW_DIR`;
`engine --continuity-flow ASSOC FLOW/flow.bin CONFIG NEW_DEFORM_DIR`;
`standing_ball_pilot.py --observations ASSOC --video KEYS --output NEW_BALL_DIR`;
`engine --ball-proxy CONFIG BALL/ball-verified-uv.bin BALL/ball-verified.bin`;
`standing_continuity_page.py` with experiment/baseline/video/scene/vendor/output.
Exact current reproduction source hashes and output hashes are in JSONevidence;
producer snapshots evolved during these bounded experiments before integration.

Public formats: UPMESH02keepsUPMESH01header/body and appends45XYZf32nextnodes,
2344B/body. Original1804Bbody still supported. BALLRAY1records are44B after
12Bheader; unknown tag0. Source time/index retained; all portal files<8MiB.
Flat package-reviewed6134782B, manifest
32b3d8cb9431f457af0d149ea8c13c3c3c1f75fe4d2841d4fa7b32349bdbf11c.
It reuses the already published original reference MP4 by relative URL and
contains a paired baseline page, feet comparisons and12sRGB, no full900scopy.

## Checks and independent decision

34Rust tests passed, including observed toes below ankle, confirmed short gap,
long gap not filled and no duplicated people at ambiguous crossing. Four Python
tests passed: reversible flow, inconsistent flow rejection, nonconsecutive
sampling rejection and no publication of unverified ball candidates. Five
Python adapters parse; node syntax checks pass. No model-download tests.

Chromium `chrome-continuity-reviewed` exercises 0/6/7.4/9.6/11.6s, original source
PTS1344.145/1350.095/1351.496/1353.706/1355.706, static floor, orbit/seek camera
independence, nonrigid node changes, playback and noJSexceptions. Ball visible
6/7.4 and hidden0/9.6/11.6, including the boot-drift point. Counts10/8/10/12/11
and inferred0/2/0/3/0 are estimates, not ten verified people. Baseline on the
same RGB/time has10/7/10/9/11; differing counts do not establish accuracy.
Baseline browser's initial receipt had generic upgraded-mode labels; assertions
actually took its baseline branch. Label clarification is metadata, not a
claim of a second unchanged execution.

Independent critic00:36ART inspected actual final captures and warnings. It
permits publication as a CRITICALPARTIALCOMPARISON after removing the false
ball and overstrong identity text, not as satisfactory continuity/feet/anatomy.
9.6s still shows fragments/deformation; no900s rollout. The role now explicitly
requires feet, persistence and ball checks, not just pipeline completion.
Exact inherited reviewer modelID is unverified; no Fable/Astra identity claim.

## Publication blocked by automatic approval review

Nexo verified14files/6134782B read-only. At00:43ART automatic review rejected
publication to the existing authenticated Fútbol portal because trusted direct
user authorization for this package was not available in its session. Owner
quotes from the coordinator history were supplied for a reviewed retry;00:45ART
the same action was rejected again because assistant-relayed quotes are not
accepted as trusted user evidence. No files copied, catalog changed or service
restarted. No alternate publishing path or further retry. Direct authorization
in Nexo or its recognized approvalUI is required. Frozen bundle and all local
results remain available; previous portal reports remain unchanged.
