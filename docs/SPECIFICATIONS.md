# Specification sources

- **U1:** user request, 2026-10-01: archive match 36058628, keep kickoff detection speculative, evaluate local GPU, adopt sibling multiagent/Agetor methodology and atomic commits.
- **R1:** sibling `rpolyhedra_build`, revision `ea2855448d568b4ec3a96e1d47e4569c65a3ec40`, clean when inspected. Read AGENTS.md atomic commits/quota/audit sections, roles/skills, Agetor adapter and PORTING checklist. Exact original hashes: `specification-sources.json`. These are project conventions, not an external standard.
- **P1:** existing README, pyproject.toml and source/tests establish Python 3.10+, external storage and optional GPU dependencies.
- **A1:** sibling Agetor implementation; source revision and actual validation recorded in the destination audit. Core version does not prove its build revision.
- **G1:** local skill-creator guidance read 2026-10-01; used concise skills and structural checks.

## Configuration-to-source mapping

Atomic commit and quota rules preserve R1. `.agents/` preserves its packaging and access/model contracts, replacing geometry with a video specialist per U1/P1. Agetor uses unique `futbol-beelup` profiles and versioned sequential routine/design pipelines, two correction rounds and no fan-out. Executor uses P1 Python checks. The bounded kickoff pilot is a local decision requiring manual timestamps and cost measurements before scaling.

## Agetor setup adapter

Source hashes detect profile drift. Different pipelines require new versioned names. Task creation pins clean HEAD and remains unstarted. Configuration does not authorize launching tasks. Model execution, account entitlement and runtime permissions remain unverified until actual launch. See [destination audit](audits/2026-10-01-agetor-port.md); no sibling PASS result establishes local validation.

- **U2:** user instructions, 2026-10-01: use `~/home.codex` as the workspace boundary, move data to `~/home.codex/data/futbol-data`, call the coordinator `@agente_coordinador`, launch no subagents unless explicitly requested, and commit each coherent completed change. These supersede inherited orchestration defaults.
- **U3:** user catalog request, 2026-10-01: download by Beelup ID, record match date and venue, defer analytical labels. Player metadata evidence is stored alongside each external archive in `page-metadata.json`.

- **U4:** user request, 2026-10-10: archive `https://beelup.com/player.php?id=36427240` and include it in the existing match catalog. U3 defines catalog fields; the supplied page and playlist provide recording metadata, not verified kickoff times. See [archive validation](audits/2026-10-10-match-36427240.md) for input revision, preservation evidence and checks. Staging follows the user's 2026-10-04 temporary-directory instruction (`~/home.codex/tmp`).

## Nexo reporting specification — 2026-10-19

Owner request: important project updates every 20 minutes when relevant, immediate
questions and detail on demand in the existing private Telegram bot. Local scope:
[reporting SPEC](nexo-reporting/SPEC.md), NPR-01–08. Canonical proposed contract:
`metodologia-ia/specs/telegram-project-updates/project-contract.md`,
`nexo.project-update/1`. This is a project requirement and local design, not an
external standard or implementation evidence. Producer, integration tests and
activation remain pending; no models, domain jobs or messages were launched.

## Match 37078942 and GPU research — 2026-10-25

- **U5 (project requirement):** user request in this conversation, 2026-10-25:
  archive `https://beelup.com/player.php?id=37078942` at the highest available
  source quality, retain its match date, and include it with the existing matches.
  The user also requested references for local NVIDIA analysis and offered to
  supply player rosters. This does not establish player identities or authorize
  launching subagents.
- **B5 (publisher metadata):** Beelup player page and its full-match M3U8 playlist,
  retrieved 2026-10-25. The page title, `inicio_video`, and `og:description`
  agree on 2026-10-19, 20:00, DISTRITO FUTBOL RACKET / Cancha 3. The playlist
  identifies 16 original MP4s in sequence. This supports the recording date,
  venue and source order; it is not a manually verified kickoff timestamp.
  The partial archive retains the retrieved page, playlist, probes and local
  media hashes. The 21:05–21:10 original remains unavailable; the match is
  explicitly incomplete and was not added to the completed-match catalog.
  See [download evidence](audits/2026-10-25-match-37078942.md).
- **E5a (exploratory implementation reference):**
  [Roboflow Sports soccer example](https://github.com/roboflow/sports/tree/main/examples/soccer),
  README models/modes and `main.py`, retrieved 2026-10-25. Supports considering
  player/ball detection, ByteTrack tracking, team classification and a pitch radar.
  The source accepts an explicit device. Its pitch geometry and pretrained
  broadcast-footage models are not validated for this amateur fisheye footage.
- **E5b (exploratory implementation reference):**
  [Ultralytics tracking documentation](https://docs.ultralytics.com/modes/track/),
  supported trackers and tracker configuration, retrieved 2026-10-25. Supports
  considering an explicitly selected ByteTrack or BoT-SORT baseline with local
  weights and a fixed NVIDIA device. Track IDs are not verified player names.
- **E5c (research reference):**
  [SoccerNet Game State Reconstruction](https://github.com/SoccerNet/sn-gamestate),
  README task description and single-video baseline, retrieved 2026-10-25;
  associated paper [arXiv:2404.11335](https://arxiv.org/abs/2404.11335).
  Supports considering tracking, identification and pitch-coordinate reconstruction.
  RTX 3060 runtime/memory and small-pitch calibration remain unverified.
- **E5d (research reference):**
  [SoccerNet Action Spotting](https://github.com/SoccerNet/sn-spotting), README
  task description and benchmark methods, retrieved 2026-10-25. Supports later
  investigation of event timing; transfer to these recordings remains unverified.

E5a–E5d describe available approaches, not external standards or adopted runtime
dependencies. Live documentation and repository branches were consulted; no
immutable implementation revision has been adopted. Local design proposal:
begin with a manually reviewed 30–60 second clip, one GPU worker, fixed local
weights/device, source timestamps, measured runtime and peak VRAM, before scaling.
Existing P1/ROADMAP evidence covers the project's local highlight-analysis and
tracking commands; historical checks are not fresh inference validation.

## SDD, upscaling and highlight requests — 2026-10-25

- **U6 (project requirement):** user request in this conversation, 2026-10-25:
  run bounded local video-upscaling experiments, report open-source licensing,
  NVIDIA compatibility and model-weight disk sizes. The user reports that a
  prior fisheye correction looked good; its exact file/settings are not yet
  identified in this checkout's output directory. The owner usually wears blue;
  teams are white versus black/colored, and an Argentina jersey may be white.
  A per-match nickname/team roster will be supplied later. These statements are
  identity/team hints, not frame-level verified annotations.
- **U7 (project requirement):** subsequent user request in this conversation,
  2026-10-25: write specs before implementation, use atomic commits, request
  Fable/Astra reviews, and explore multiagent infrastructure without assuming a
  production architecture. Desired product outputs: match result/best plays,
  separate owner highlights (including goals and goalkeeper saves), and replays
  of goals/best plays in summaries. See [spec index](specs/README.md).
- **SR6 (external implementation reference):**
  [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/tree/a4abfb2979a7bbff3f69f58f58ae324608821e27),
  revision `a4abfb2979a7bbff3f69f58f58ae324608821e27`, retrieved 2026-10-25:
  model zoo, inference examples and LICENSE (BSD-3-Clause). Supports the explicit
  native-scale distinction between general-x4v3 and x2plus, and a tiled local
  image-upscaling baseline. It does not establish temporal consistency or
  football fidelity. Official GitHub release asset metadata reports
  `realesr-general-x4v3.pth` (v0.2.5.0), 4,885,111 bytes, and
  `RealESRGAN_x2plus.pth` (v0.2.1), 67,061,725 bytes. Asset metadata is retained
  under `~/home.codex/tmp/upscale-pilot-20261025`; no publisher digest was supplied
  in those API responses. Compute local SHA-256 when downloading.
- **SP6 (external implementation reference):**
  [Spandrel](https://github.com/chaiNNer-org/spandrel), README usage and LICENSE
  (MIT), retrieved 2026-10-25; [PyPI 0.4.2](https://pypi.org/project/spandrel/0.4.2/)
  metadata reports torch, torchvision, safetensors, numpy, einops and
  typing_extensions dependencies. Supports loading explicit local model files
  through `ModelLoader`/`ImageModelDescriptor`; it does not provide the project's
  timing, tiling, video export or acceptance policy. Pin the installed package
  version and wheel hash in execution evidence before claiming reproducibility.
- **L6 (external licensing evidence):** source LICENSE files retrieved 2026-10-25:
  [Roboflow Sports MIT](https://github.com/roboflow/sports/blob/main/LICENSE),
  [Ultralytics AGPL-3.0](https://github.com/ultralytics/ultralytics/blob/main/LICENSE),
  [SoccerNet Game State GPL-3.0](https://github.com/SoccerNet/sn-gamestate/blob/main/LICENSE),
  [SoccerNet Spotting MIT](https://github.com/SoccerNet/sn-spotting/blob/main/LICENSE).
  These establish repository code licenses, not a blanket license for every
  dataset, dependent component or pretrained checkpoint. The official
  [Qwen3-VL-4B model card](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct)
  reports Apache-2.0; the installed Ollama variant is separately identified by
  its local manifest and historical ROADMAP digest.

UP-001's two-second sample, common 2× output, explicit device/tiling and ten-minute
cap are local experiment decisions under U6 and SR6. HL-001's uncertain identities,
score states and shared event ledger, RP-001's replay/source mappings, and MA-001's
read-only sequential reviews are local designs under U7, not external standards.
Existing role/profile definitions are reused; no new orchestrator is activated.

## LAN comparison delivery and Nexo reporting — 2026-10-25

- **U8 (project requirement):** user follow-up, 2026-10-25: publish the existing
  upscaling comparisons at `https://192.168.1.99:8870/`. The user subsequently
  explicitly authorized scoped MP4 support, service reload and notification to
  Nexo. See [delivery spec](specs/lan-upscaling-comparisons.md).
- **FB8 (pre-change implementation evidence):** Nexo `nexo/file_browser.py`,
  revision `f86cfa20ff5f71244358a32cdb0dbd1c4572b790`, source SHA-256
  `04d471d125bb05f51e6ef72b721dab685a40264437f4e78d2157984ae356b7a5`,
  read 2026-10-25: MIME allowlist, file reading/preview and refused mutations.
  Before integration the viewer lacked MP4 support and a Futbol media registry.
  The unauthenticated endpoint returned Basic-auth 401. The separate GoAccess
  catalog was not a general media-upload interface.
- **Implementation evidence:** Nexo revision `05a2b8d` and its media tests and
  distinct Astra review establish the scoped implementation. Actual authenticated
  LAN hashes/ranges verify delivery; the official project-event receipt verifies
  Nexo ingestion. See [delivery audit](audits/2026-10-25-lan-comparisons.md) and
  [reporting activation](nexo-reporting/ACTIVATION.md). These are implementation
  evidence, not external standards or user quality acceptance.

The local design retains existing authentication and external media storage,
registers only five comparison assets, and verifies MIME, range and policy
behavior. Owner playback and visual acceptance remain pending. Reporting is a
manual milestone plus existing resource controls; a continuous producer and full
NPR adapter/phone acceptance have not been implemented.

## Football model pilot and personal highlight criteria — 2026-10-25

- **U9 (project requirement and explicit authorization):** user follow-up:
  goalkeeper role varies; prioritize personal dribbling, passing and shooting as
  well as saves. Download the inventoried small football checkpoints without
  further confirmation, then test after upscaling delivery. Candidate criteria:
  beating several opponents, passing/touch sequences ending in a shot, and shots
  saved by a keeper. Self-assessment and shirt color are hints, not measured
  ability or confirmed identity. See amended HL-001 and
  [bounded pilot spec](specs/football-event-pilot.md).
- **FW8 (publisher implementation/metadata):**
  [Roboflow Sports setup](https://github.com/roboflow/sports/blob/main/examples/soccer/setup.sh)
  and [team classifier](https://github.com/roboflow/sports/blob/main/sports/common/team.py),
  retrieved 2026-10-25. Linked Drive IDs and HEAD attachment/length metadata
  established the three detector sizes. These mutable references are not adopted
  source revisions; downloaded files are pinned by hashes in external sources.json.
  The [official SigLIP checkpoint](https://huggingface.co/google/siglip-base-patch16-224/blob/main/model.safetensors)
  and Hugging Face tree metadata established its size and publisher SHA-256;
  revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` pins that download.
  See [downloaded inventory](football-models.md).
- **Implementation evidence:** the quota-guarded detector run and rejected local
  vision RAM admission are recorded in the
  [detector audit](audits/2026-10-25-football-detectors.md). They establish a
  reproducible object-detection baseline, not football-event accuracy. The pilot
  bounds, CUDA0 serialization and unchanged admission limits are local decisions.

A later user message states that visual upscaling validation has not yet occurred.
Retain it as pending and do not expand further trials ahead of that review.

## Owner appearance hints and identification sequence — 2026-10-25

- **U10 (user-supplied context and project requirement):** latest follow-up in
  this conversation, 2026-10-25: visual upscaling review remains pending; afterward
  the user wants automatic interesting-play detection and asks whether the owner
  has been identified. Reported appearance: sometimes a headband, green or pink
  boots, blue socks, black shorts or gray jogging pants. These are unverified
  per-match hints with alternatives, not confirmed track labels or mandatory
  features. No inference was executed in response to these hints.
- **Local design decision under U10:** amend HL-001 with a first identification
  slice of at most ten source seconds and six candidate crops, after owner
  upscaling review. Require owner confirmation linked to source/track evidence;
  preserve uncertainty across occlusion, track changes and different matches.
  Existing detector evidence establishes no confirmed owner identity. Clothing
  and synthetic upscale detail cannot replace that confirmation. The coordinator
  reviewed the documentation change; runtime identification remains untested.

## Selected upscaler and fisheye comparison — 2026-10-25

- **U11 (user requirement):** latest follow-up, 2026-10-25: use Real-ESRGAN
  x2plus, compare after fisheye correction, and evaluate correcting a complete
  view versus a region of interest generally around the ball. This selects the
  model without establishing detector or corrected-video quality. See the
  [bounded comparison spec](specs/dewarped-upscaling-comparison.md).
- **F11 (implementation reference):** local FFmpeg 8.0.1 help,
  `ffmpeg -h filter=v360`, inspected 2026-10-25: supported input/output
  projections, interpolation, FOV and yaw/pitch controls. Retain its text/hash
  with the pilot. The official manual URL
  https://www.ffmpeg.org/ffmpeg-filters.html#v360 could not be fetched by the
  browser; no unobserved manual content is treated as evidence. Official indexed
  source https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_v360.c
  corroborates those controls but is mutable, not a pinned implementation.
  Neither source establishes camera calibration.
- **P11 (existing project implementation evidence):** `dewarp` in
  `src/futbol_beelup/cli.py` and `follow`/`camera_path` in
  `src/futbol_beelup/postprocess.py`, read at revision `7ac1ceb`. Current dewarp
  uses an approximate rotate/v360 cylindrical view; following crops an already
  defined source coordinate system and is not lens-aware steering. Prior custom
  dewarp settings remain unavailable. The existing ball pilot has false positives.

Local design under U11: preserve wide context for analysis, directly reproject
the selected viewing direction from the original and upscale only the final
view. The bounded comparison uses provisional fixed framing, not automatic
following. Lens calibration, ball association and moving-camera quality remain
unverified. Full-match corrected/upscaled rendering is not launched by this slice.

## Ten-minute corpus benchmark and reported play start — 2026-10-25

- **U12 (explicit request):** the user asks to finish the proposed short test,
  then run wide fisheye correction and x2plus on ten minutes of the earliest
  corpus video, clock labels 20:20–20:30, measuring time and moving supported
  processing to the GPU. The user reiterates x2plus over the other variants.
  Reported start of play around 20:10–20:15 is a search hint, not verified kickoff.
  See [long benchmark spec](specs/ten-minute-fisheye-upscaling.md).
- **Archive implementation evidence:** the existing catalog identifies 35379808,
  2026-09-14, as the earliest complete match. Its page title labels 20:00 while
  originals.json begins with URL labels 20:05–20:10. Sum actual preceding
  container durations to map the 20:20 original into the combined media; retain
  source/metadata hashes in execution evidence instead of treating page time as
  exact recording origin or kickoff.
- **Local capability evidence:** FFmpeg 8.0.1 filter listing includes CPU v360,
  CUDA decoding and NVENC encoders, but no GPU v360 implementation. Availability
  listings require actual codec execution checks. GPU codec use and bounded
  untiled FP16 inference are local experiment decisions; no new model is chosen.

## Bounded render completion reporting — 2026-10-25

Authority: the owner's existing U8 request to notify Nexo/supervise the project,
applied to the U12 long-running benchmark. Local design: one running milestone
and one deterministic terminal report, observing only that job for at most eight
hours plus ten minutes. Use the existing official project-events schema/CLI,
separate CPU-only Nexo transport quota and project-relative durable evidence.
No second coordinator, model invocation, inference retry or automatic quality
acceptance. The source contract and exact activation/receipt are recorded in
docs/nexo-reporting/ACTIVATION.md; the final result remains pending at activation.

## Geometry rejection, compute cap and mandatory GPU queue — 2026-10-25

- **U13 (superseding owner instruction):** the user rejects the provisional
  fisheye examples, asks for actual comparison/runtime status, and replaces the
  ten-minute video render with an experiment taking at most one hour total,
  thirty minutes per method. Correct and visually review fisheye first. The
  previously selected x2plus model is unchanged; accepted geometry is not known.
- **U14 (explicit integration requirement):** all future GPU tasks must be
  submitted to Nexo's shared dispatcher/queue; ask Nexo for its integration
  details. This authorizes contacting the existing Nexo task, not launching a
  second coordinator, bypassing the queue or implementing it in Futbol.
- **N14 (Nexo design evidence):** specs/gpu-training-queue/spec.md in Nexo,
  inspected2026-10-25 as a locally modified design, not an immutable implemented
  API. Defines typed approved workers, persistent exclusive lease, idempotency,
  resource admission, states/checkpoints and priority for Nexo interactive work.
  Design alone does not establish an operational submission interface.

Local execution/validation scope and pending decisions are recorded in
docs/specs/fisheye-validation-and-queued-comparison.md. The rejected render was
explicitly stopped; snapshot/segments preserved. A direct request was sent to
the existing Nexo task for its actual interface before any new GPU work.

The owner subsequently confirmed wide/local views, both x2plus, and cannot
recall the first accepted dewarp experiment's file/settings. Nexo replied with
its dispatcher contract (docs/gpu-dispatcher.md in the Nexo repository): still
under review, profiles empty, no submission authorized. Record immutable source
hashes/revisions when implementing the eventual approved worker, not from an
uncommitted contract draft. Local CPU line-fit evidence is an optical hypothesis
and does not establish a true161.63-degree physical lens or accepted geometry.

Measured CPU follow-up: under a fixed-center equidistant hypothesis, the46
reviewed near-sideline points yield f363pixels by minimizing a ray-plane singular
value ratio over f220..550. This is a local optical/model-fitting decision, not
an external standard. Tests use known synthetic straight-line geometry; the
real-camera fit and its limits are recorded in
docs/audits/2026-10-25-fisheye-line-fit.md. Owner image review and independent
geometric validation remain pending; these tests do not authorize GPU execution.

## Project-grouped reports and GPU geometry question — 2026-10-25

- **U15 (owner requirement):** publish current fisheye views as a report and group
  reports by project in the existing page. Obsolete reports may be removed later;
  current scope preserves them and marks superseded experiments explicitly.
- **U16 (owner question):** can fisheye correction run on GPU? Official PyTorch
  grid_sample documentation (retrieved2026-10-25, URL in the bounded spec) supports
  CUDA coordinate-grid sampling. Reusing a geometry map before x2plus is a local
  proposed design, not measured compatibility or implemented acceleration.

Scope and checks: docs/specs/project-reports-and-fisheye-review.md. Nexo owns
viewer grouping/transport; Futbol owns exported report content and quality claims.

## Vertical goalposts after dewarping — 2026-10-25

- **U17 (owner feedback and requirement):** reconstruction looks fairly good;
  inspect the posts and add perspective correction to make them more vertical.
  Preserve the current reconstruction for comparison. No GPU launch is implied.
- **Implementation evidence:** previous363px equidistant hypothesis and exact
  v360 view-pair parameters, not a full camera calibration.
- **External reference:** FFmpeg v360 docs/source, retrieved2026-10-25; URLs and
  bounded CPU acceptance in docs/specs/vertical-goalposts-review.md. Gravity fit
  and off-axis framing remain local decisions requiring measured review.

## Wide-field goal proportions — 2026-10-25

- **U18 (owner feedback):** verticals improved but goals look too large; assess
  horizontal proportions and recommend best practice. Preserve prior results.
- **P18 (external projection reference):** Sharpless/Postle/German2010 Pannini
  DOI10.2312/COMPAESTH/COMPAESTH10/009-016 and Hugin official geometry docs,
  retrieved2026-10-25. Wide rectilinear projection has peripheral stretching;
  Pannini is an alternative preserving ideal verticals with other line tradeoffs.
- **C18 (external camera reference):** OpenCV4.13 fisheye model/calibration/maps,
  retrieved2026-10-25. Full URLs/limits in docs/specs/wide-field-proportions.md.

Separating a context view from local perspective exports is a proposed local
workflow, not a universal football-model input requirement or proven calibration.

## Pannini ROI and super-resolution order — 2026-10-25

- **U19:** owner chooses Pannini and authorizes a few sampled frames to compare
  central framing, upscaling and projection order. No complete-video run implied.
- **R19:** official OpenCV inverse-map docs, Real-ESRGAN upstream model/tile/context
  implementation, Hugin view/FOV docs and PyTorch grid_sample coordinates,
  retrieved2026-10-25; URLs/sections/limits in the bounded operation-order spec.
  None establishes a best end-to-end ordering. Camera-aware crops, global tile
  anchoring and three-method comparison are local design decisions.

Scope/gates: docs/specs/pannini-roi-upscale-order.md; all GPU work through Nexo.

## Clean checkout and queued pilot authorization — 2026-10-25

- **U20 (explicit owner authorization):** the user asks whether OpenCV is used
  and instructs applying the clean checkout needed for the prepared tests. This
  resolves the pending independent documentary closure question for U4/U5 and
  authorizes proceeding with the reviewed U19 still-image pilot through Nexo.
  Historical audits are closed in separate commits; no media/catalog mutation.
- **Implementation distinction:** prior review frames use OpenCV CPU; the prepared
  worker applies geometry with Torch CUDA grid_sample and native2xplus CUDA, while
  OpenCV handles image IO/reference interpolation. CPU assembly/transfers remain.

The bounded spec/resource/profile controls remain unchanged. No direct CUDA
launch, substitute model or larger video campaign is authorized by this closure.

## Pannini pilot implementation evidence — 2026-10-25

U19/U20 authorize the central Pannini order comparison and clean checkout. Local
experimental decisions and referenced primary geometry/SR documentation remain
as mapped in docs/specs/pannini-roi-upscale-order.md; they do not prescribe a
universal processing order. Input implementation b55e7c1 ran once via Nexo's
registered profile and completed. Exact runtime/hashes/limits and the independent
Codex gpt-6-astra content review are in the Pannini result audit and adjacent JSON.
The choice of ROI projection then x2plus is a measured local design candidate;
owner visual acceptance, temporal consistency and metric lens calibration remain
unverified. Report template contains the actual still measurements, not a video
throughput claim.

## Version 2 moving examples — 2026-10-25

- **U21 (project requirement):** owner asks to test version 2 following the still
  comparison: central Pannini then x2plus. Scope and local design bounds are in
  docs/specs/pannini-roi-video-pilot.md, written before implementation. Reuse
  pinned camera/model/environment evidence; preserve source PTS for 150 selected
  frames and clearly distinguish 25fps viewing exports from VFR source timing.
  Three two-second clips, one Nexo run capped at300s including termination grace;
  pending visual acceptance. No complete-match render or new calibration implied.

U21 implementation evidence: the exact reviewed8e80c88 worker completed once
through Nexo;150 frames,115.894s, no retry. Adjacent video result audit/JSON
preserve runtime, original PTS, MP4 full decoding, hashes and limitations. Report
contract hardening768d9e4 occurred after terminal and does not alter GPU output.
Owner visual acceptance and temporal image-quality conclusions remain pending.

U21 delivery evidence: Nexo f0bad5e registers22 immutable assets in the Fútbol
group with pending owner visual acceptance. Distinct gpt-6-astra content/registry
review passed; single viewer reload and HTTPS hashes/ranges/authentication passed.
Result audit records proof; no transport-code, model or GPU-policy change implied.

## Session closure and agent handoff — 2026-10-26

- **U22 (project requirement):** owner requests a handoff for Claude or another
  agent, closes this session and plans to resume in the coming days. Implemented
  as docs/HANDOFF.md with a README entry point. Preserve completed evidence,
  consumed queue attempts and pending owner visual acceptance; no new experiments,
  reviews, downloads or services are authorized by this documentary closure.
  Sources are U21 and its result audit/JSON, earlier archive/detector/stop audits,
  current workspace instructions and read-only own queue status at closure.

## Match rosters — 2026-11-03

- **U23 (project requirement):** owner sends team lists per match and asks to keep
  the message and structured information; states the names are pseudonyms, not
  personal data. Implemented as docs/specs/match-rosters.md and docs/rosters/,
  following the HL-001 roster contract. Displays head teams Blanco/Negro without
  color symbols on names. Files: 37434351 (2026-11-02, owner reports about 10-7,
  White by inferred attribution); 37078942 (2026-10-19, partial archive, Black won
  by inferred attribution); 2026-10-26 (no recording, White won per owner); 36427240
  (2026-10-05, partial teams, owner does not recall them); 36058628 and 35379808
  (2026-09-28 and 2026-09-14, teams unknown). No score except the first. Validation:
  the spec's JSON check, 10 players each. Owner as Ale is implied by the owner, not
  stated outright.

## Archive gap reporting — 2026-11-03

- **U24 (project requirement):** owner requires being told about gaps in a match at
  the moment they are found, because the source cannot be recovered later. Implemented
  as a rule in AGENTS.md. Evidence: docs/audits/2026-11-03-match-37434351.md.

## Review candidates, viewer and play zoom — 2026-11-03

- **U25 (project requirement):** owner asks for semi-automatic high-impact candidates, a
  Beelup-like interface for matches, machine notes and manual notes, and an exercise that
  zooms on the play, zooms out on long passes and upscales after the zoom. Implemented as
  docs/specs/HL-002-candidates-viewer-and-zoom.md. Evidence:
  docs/audits/2026-11-03-candidates-viewer-zoom.md. x2plus remains unrun, pending owner
  review of the camera path and a Nexo profile. Local design decisions: audio first, motion
  heuristic on CPU, viewer on localhost.

## Fisheye correction from a camera model — 2026-11-04

- **U26 (project requirement):** owner asks that the viewer show the corrected image by
  default, that an established library method replace the earlier one, and for Lean proofs
  where possible. Owner will measure Cancha 3's goals and pitch, and suggests also measuring
  the camera position and finding out the lens. Implemented in part as
  docs/specs/FE-001-fisheye-correction.md. Evidence: docs/audits/2026-11-04-fisheye-lines.md.
  External model: Kannala-Brandt as implemented by OpenCV cv2.fisheye 4.14.0; published docs
  not read (HTTP 403). Local decision: line-only fit is provisional, and selection uses
  held-out lines. Browser rendering remains unverified; Lean proofs compiled, see audit.

## View without perspective — 2026-11-04

- **U27 (project requirement):** owner reports goal verticals diagonal and near players huge,
  asks to check that goals stay vertical, and asks for an isometric view that removes
  perspective. Implemented as a bounded exercise in docs/specs/FE-002-isometric-view.md, using
  the pose from FE-001. Evidence: docs/audits/2026-11-04-fisheye-lines.md. Local design decision:
  a fixed camera has correct perspective-free geometry only on the ground, so bodies are
  placed as upright cards at their feet instead of being projected.

## Review tool and pipeline validation — 2026-11-04

- **U28 (project requirement):** owner asks for fisheye as an option only, stepping through a
  mark type with arrows, playing from 2 s before for 5 s with both values editable, hotkeys
  for fast decisions, marking involved players from the roster, colors per mark type and a
  running score, and asks how to validate the pipeline. Specified in
  docs/specs/HL-002-candidates-viewer-and-zoom.md. Owner states the 2026-11-02 match started
  at video minute 18 and that kickoffs reveal goals. The review tool's browser behavior awaits
  owner use; `experiments/test_match_viewer.py` covers the server only.

## Match 37966912 preservation and teams — 2026-11-17

- **Owner request, 2026-11-17:** archive player37966912 to the existing base,
  with all parts preserved; owner allows several days and emphasizes no missing
  video. Team pseudonyms and blue-shirt ambiguity are recorded verbatim in
  docs/rosters/37966912.json. Spec: docs/specs/archive-37966912.md.
- **Publisher evidence, retrieved 2026-11-17:** player title, inicio_video and
  og:description agree on2026-11-16,20:00,DISTRITO FUTBOL RACKET / Cancha3;
  playlist lists16 originals, source clock20:00–21:20 with contiguous offsets.
  Saved original page/playlist and hashes establish the evidence; recording
  clock is not confirmed kickoff.
- **Implementation references:** existing cli.original_urls/playlist_url/probe,
  catalog.FIELDS/parse_page_metadata, and docs/specs/match-rosters.md at input
  revision84b763c. Local task worker preserves the same original stream and
  concat method while honoring overriding TMP and escritura-disco buffer rules.
  No jersey-color classifier, visual player identification or score is asserted.
- **Workspace rules:** user daily-fetch instruction2026-10-29 and disk-buffer
  instruction2026-11-10, implemented by fetched origin and bounded archive writes.
  Exact fetch result, revisions, IO counters and runtime checks in the task audit.

## Transfer to Claude — 2026-11-19

Owner requests “pasaje a claude”. Update docs/HANDOFF.md and its README entry
using current local evidence, without launching Claude or further experiments.
Sources: completed37966912 audit/roster at00536ac, working FE-001/FE-002/HL-002
specs and geometry audit, preserved dirty-worktree inventory, historical October
result audits, current archive-status/catalog read-only checks and current user
workspace/buffering instructions. Distinguish prior runtime evidence from checks
performed today. Daily git fetch origin succeeded; no pull/merge/reset.

## Local3D reconstruction specification — 2026-11-19

- **Owner request and clarification, 2026-11-19:** corrected fisheye looks3D;
  research locally installable reconstruction methods, write the SPEC and leave
  it for Claude. Camera fixed, but moving/turning objects can be seen from other
  relative directions. FE-003 preserves this hypothesis and separates actual
  body motion from same-center virtual reprojection. This delivery installs,
  downloads and executes no models and launches no agent.
- **MoGe source:** Microsoft README/code license at74fbce054ebed49800de42d0ad0e83495065719a;
  pre-v3 candidate925b8ed835a7a9cdb7578ba15c658a0afc969030. Supports monocular
  point/depth/normal geometry, optional FOV and version-specific runtime choice.
  Selected Ruicheng/moge-2-vits-normal revision26b477f41595707c5db6770294c0d1721e8ed4ed:
  publisher metadata says MIT, model.pt140550416B; exact LFS digest in inventory.
- **DA3 source:** ByteDance-Seed/Depth-Anything-3 at3d835ec1a5802d64a8b8b15f817a1ab54809bfe4,
  README model table/API/license. Selected depth-anything/DA3-SMALL revision
  e08cab65ca0ec38e7826075418411ab90cab4da3: Apache2.0, safetensors137248940B.
  Supports relative depth/pose conditioning, not its own Gaussian or metric head.
- **Other official references:** SHARP README/LICENSE_MODEL at
  aed6527499ef91cba3b54c18d49a870f25947190 (single-image Gaussian rendering,
  research-only model terms); VGGT README/LICENSE.txt at
  a288dd0f14786c93483e45524328726ab7b1b4ce (geometry and checkpoint-specific terms);
  SAM3D Body README/INSTALL/LICENSE atb5c765a0d89d789985e186d396315e7590887b94
  (human meshes, optional prompts, checkpoint access and SAM License).
- **Camera reference:** https://colmap.github.io/cameras.html, Camera Models and
  Projection sections retrieved2026-11-19: distinguish fisheye from pinhole and
  preserve camera-coordinate conventions. Does not establish our lens accuracy.
- **Project/local design sources:** working FE-001/FE-002/HL-002 and lens config
  are implementation evidence, not metric ground truth. Current
  arquitectura-software skill (read2026-11-19) requires Rust engine/CLI and pinned
  dependencies; escritura-disco requires buffered block output and IO measurement.
  FE-003 sample limits, control comparisons and validation are local decisions.

Immutable URLs, documentation hashes and published weight metadata are stored in
`docs/research/3d-sources-2026-11-19.json`; retrieval2026-11-19T03:25Z. References
are not runtime/VRAM compatibility evidence. FE-003 status is specified for Claude;
no independent reviewer or implementation validation is claimed.

## Local3D exploratory probe and local viewers — 2026-11-19

- **Owner requests, 2026-11-19:** a short exercise to judge promise, a larger model,
  feedback on a page, then same-center rotations of the corrected camera as model
  input; finally "visores siempre locales", recorded in AGENTS.md (Local viewers) and
  forwarded to Metodología for twin SPECs in other projects. Evidence and limits:
  FE-003 amendment of this date.
- **MoGe2 ViT-L weights:** Hugging Face Ruicheng/moge-2-vitl-normal revision
  cb0e8bbd6b1e243589717c78e750b1ba4c093acf, API metadata retrieved2026-11-19:
  license mit, model.pt1323815904B, LFS SHA256
  280741fd09bc3f403ccff9967784c2a391b52d2c0742ae3efdb21d9f90cc1a01; local digest matched.
- **three.js r128 (MIT):** cdnjs three.js/r128/three.min.js SHA256
  9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2 and npm
  three@0.128.0 examples/js/controls/OrbitControls.js SHA256
  02bb4ade710f3e607329e37a21f098bc3ac70eb6e33daf8a65e79f4db785e7b2, retrieved
  2026-11-19, pinned in experiments/scene3d_page.py and inlined into the local page.
- **Local design decisions:** five-view rotation set, shared-ray scale alignment and
  median disagreement metric, and the self-contained viewer. Rotations add coverage
  and consistency checks, not parallax; no metric or accuracy claim.

## Specialist in camera geometry and3D reconstruction — 2026-11-22

Owner requests continuation by @agente_coordinador, a specific specialist role
using Fable, primary papers as needed, and consideration of local12GiB GPU and
small AI for questions. Scope/review contract: docs/specs/FE-003-specialist-review.md.
Role: .agents/roles/geometry-3d.md. Automatic review rejected a private-source
prompt before launch; actual invocation used only public generic questions and
WebSearch/WebFetch. Fable5.2 report and unattributed Haiku5.5 usage are recorded
without substitution claims; one325.324s run, bibliography/source-access limits
in docs/research/3d-specialist-fable-2026-11-22.md and specialist audit/JSON.

Core primary sources independently read2026-11-22: UniK3D paper arXiv2503.16591
(universal-camera spherical3D) and official lpiccinelli-eth/UniK3D README/API;
360MonoDepth arXiv2111.15669v2 (tangent-view depth alignment/blending);
GVHMR arXiv2409.06662v1 (gravity/world-grounded human motion). They motivate
candidates/validation, not our measured GPU capacity or recovered player geometry.
Other report references retain their attributed fetched/memory status. No private
media uploads, new weights, installation, neural inference or GPU work.

UniK3D follow-up source pin: lpiccinelli-eth/UniK3D commit
29f7862f3c3ee79c53ef0153dfc901ce511df575, README/LICENSE and
unik3d/models/unik3d.py read2026-11-22. infer returns radial `distance=norm(points)`
and z `depth=points[:,-1:]`, with explicit camera/ray conditioning in eval mode.
Official HF lpiccinelli/unik3d-vits revision80a99bfeb8d983ca6af27125fd83c88b891e75ad
lists model.safetensors141789264B, LFS SHA2569f977d058961146582931c136cf2ce44964cff3153dae7823dd1209223489bc6.
Metadata only, not downloaded. Pinned source/weight file evidence is in
`docs/research/unik3d-source-2026-11-22.json`; licence/admission/runtime remain
separate from paper capability claims.

## Fixed temporal3D display reference — 2026-11-22

Owner continuation request authorizes the bounded FE-003-temporal-viewer-scale
slice. Existing outputs showed per-frame display normalizer changes-22.355% to
+25.605% against the first; these are not independent3D accuracy measurements.
Use a first-frame reference per model and fixed per-view depth-color limits to
avoid hiding temporal changes; per-frame mode is presentation only. Source:
existing scene3d_page.py/scene3d_viewer.html at2a8920b and saved eight-frame outputs,
with exact hashes/metrics in docs/audits/2026-11-22-3d-temporal-display.json.

Meaningful CPU regressions, Node syntax and existing loopback server tests passed;
local generated HTML has no network dependencies and its HTTP hash/listing was
checked. No browser3D interaction, new model inference or metric/body accuracy
claim. This is a targeted legacy exporter fix; durable Rust integration remains
a separate boundary. Originals and unrelated working-tree edits preserved.

## Optical sweep temporal comparison — 2026-11-22

Project authority: owner's2026-11-22 request for two/three alternatives over
seconds of footage, moving the interpreted camera and using fisheye corners to
complete scene interpretation. Bounded contract:
`docs/specs/FE-003-optical-sweep-comparison.md`; ready through proportional local
review before implementation, no additional approval gate or agent launch.
Existing specialist source: `docs/research/3d-specialist-fable-2026-11-22.md`,
at1262c5c; primary360MonoDepth arXiv2111.15669v2 motivates multi-view consistency,
but the first-frame log-scale graph/ray median is explicitly a local design.

Implementation evidence: saved eight MoGe2 nine-view arrays for match37434351,
requested938..941.5s, and provisional lens config at code baseline231b8ba plus
preserved local edits. Exact source/config/output hashes and CPU/video/HTTP
checks: `docs/audits/2026-11-22-optical-sweep.json` and `.md`. Arrays are existing
inference evidence, not a ground-truth depth dataset; requested seconds are not
verified decoded PTS. Distinguish measured sampled-ray coverage from inferred
depth, model-scale alignment, virtual camera translation and visual acceptance.
Native std-only Rust CLI owns geometry; Python adapts NPZ/FFmpeg/local reports.
No GPU/inference, new model or installation, hosted publication, hidden-surface
completion, metric body/score/identity claims. Nexo's clean-root/checkout-profile
constraint remains unchanged; UniK3D comparison is separate pending work.

## Interactive consensus and runtime estimate — 2026-11-22

Project authority: owner accepts consensus appearance and requests the actual
3D model with free camera movement plus cost for ten minutes. Contract:
docs/specs/FE-003-interactive-consensus.md. Appearance acceptance does not certify
depth accuracy. Reuse the accepted Rust median branch, original-ray samples,
first-frame graph/reference and saved eight-frame model outputs; no new inference.
Local decisions: float32 visible-surface clouds rather than a closed/inpainted
mesh; frontend camera control rather than a predefined video; flat pinned local
assets per Nexo's group-specific transport contract. No extra agent execution.

Evidence sources: eight CPU per-view inference JSONs(requested938..941.5), SHA256
in the bundle/audit manifest; comparison metrics at53853d4; existing Three/Orbit
r128 VENDOR hashes at6c90850. Independently reviewed Nexo transport patch2d62450,
SHA2562c38921ecaeb905d51683856e969b976f3dd3a37773e957ec0656bf32042e7be, supplied
as isolated patch plus receipt. This is implementation evidence, not a security
standard or permission to launch CUDA. Audit paths:
docs/audits/2026-11-22-interactive-consensus.md and.json. Distinguish measured
points/export/browser behavior, linear CPU-only54.525h inference extrapolation
at2fps/ten minutes, unmeasured GPU latency and pending owner3D acceptance.

Owner feedback2026-11-22,18:30ART updates interactive acceptance: large point
appearance is insufficient for useful3D; slightly rotating replay video is only
a potential use. Source requirements/diagnosis are recorded in
FE-003-interactive-consensus and its audit's owner-feedback section. No upscaling
preceded the saved518x388MoGe inference;256x256ray sampling and enlarged display
sprites are local implementation choices, not proof of underlying depth quality.

## Fluid gameplay demonstration — 2026-11-22

Owner18:48ART requests experiments until an interesting, fluent demonstration,
accepting pixelated videogame appearance and reduced person detail. Contract:
docs/specs/FE-003-fluid-gameplay.md. Fluency and coarse presentation take priority
over detailed person geometry, without introducing an anonymization guarantee.
Reuses the eight saved consensus clouds and original100native frames. Exact RGB
matching establishes actual keyframe PTS; output25fps retains all selected frames
while regularizing native27..51ms intervals. Sparse-depth interpolation/flow are
local hypotheses, not new25fps depth measurements or validated body reconstruction.

External API sources retrieved2026-11-22:
https://docs.opencv.org/4.13.0/de/d4f/classcv_1_1DISOpticalFlow.html (DIS presets,
calc two-image dense correspondence) and
https://docs.opencv.org/4.13.0/d4/dee/tutorial_optical_flow.html (2D displacement
convention).4.x redirected to4.13.0; installed4.14.0 interface checked via local
docstrings and bounded execution. No general version-compatibility inference.
Rendering, flow confidence thresholds, two camera profiles and style selection
are explicit local decisions. Native source hashes, exact frame matches, trial
results, browser presentation counters and publication receipt are recorded in
docs/audits/2026-11-22-fluid-gameplay.md and.json. No new neural/GPU invocation.

## GPU15minute request and shadows — 2026-11-22

Owner requests current-match20:15–20:30 GPU3D at highest quality, runtime/resource/
cost registration and cast-shadow/fixed-light validation. Contract:
docs/specs/FE-003-gpu-2015-2030.md; evidence:
docs/audits/2026-11-22-gpu-pilot-preparation.md. Source37434351recording20:00 and
actual decoder PTS establish source900..1800. Start-time advice is not a phase
label. Highest preset/mixed precision/FP32 output are from local pinned
MoGe925b8ed835a7a9cdb7578ba15c658a0afc969030,moge/model/v2.py infer, read2026-11-22.
Existing ViT-L weight revision/hash retained. Independent Nexo checkout review
SHA0416fc59d469544b238903d024ba383b0885e5451f1eeceda42bc6a07a221dbf supports
clean same-project detached worktree, not execution or quota changes. Estimated
5376MiB reservation/4608MiB Torch allocator cap is not measured total VRAM.
Full900second production and shadow/light validation remain required work.

## GPU admission result and shadow fixtures — 2026-11-22

Nexo runtime receipt and original pilot-metrics.json are measured implementation
evidence: one admitted attempt failed on the declared RSS limit before any view
completed. Model loaded on RTX3060, peak RSS1805705216B; this gives no inference
latency or15minute forecast. See docs/audits/2026-11-22-gpu-pilot-result.md. Nexo's
config/memory-projects.json MemoryHigh2GiB and admission factor1.3 explain why a
larger honest declaration needs a specific policy change. Proposed High3.25GiB,
Max4GiB/Swap1GiB retained, RAM2.25GiB and one new600s attempt remain owner-PENDING.

Owner shadow request supports FE-003-shadow-fixtures. External API specification:
https://docs.opencv.org/4.13.0/d7/d7b/classcv_1_1BackgroundSubtractorMOG2.html,
retrieved2026-11-22, apply/getShadowThreshold/getShadowValue/getDetectShadows.
The4.x URL redirected to4.13.0; installed4.14.0 bounded execution is evidence of
this used interface, not general compatibility. Shadow127/dimmed-background rule
is external API behavior; manual boxes, ground ROI, thresholds and compositing
are local candidate decisions. Ground/body/light claims remain unvalidated.

## Owner GPU retry authorization — 2026-11-23

Direct owner statements at00:37ART authorize up to6GB GPU memory and, after
clarification, temporary host-RAM MemoryHigh2to3.25GiB for the prepared second
pilot with restoration afterwards. Owner repeats "Intenta usar la gpu". This
supersedes the previous PENDING authority only; exact code/model/inputs/quality
and previous failure evidence remain unchanged. Contract and Nexo-owned apply/
restore constraints: FE-003-gpu-2015-2030; evidence:
docs/audits/2026-11-23-gpu-pilot-retry.md. This is owner authority, not a resource
measurement or blanket approval for quota increases/additional retries.

## Successful GPU pilot — 2026-11-23

Execution evidence: Nexo key futbol-beelup-auto:moge-max-two-frames-20261123-v3,
completed exit0, metrics SHA61e792e22fc648edebbd7c49e3c72951a90bdefe440775acbcbcce4aa1134bee.
Original source/code/inputs unchanged. Two frames/eighteen views, measured timings,
resources, output-hash/geometry checks and2/4/1 kernel restoration in
docs/audits/2026-11-23-gpu-pilot-retry.md and its metrics/validation JSON evidence.
This establishes bounded CUDA execution, not completed900s, verified3D accuracy,
shadow removal or a production resource grant. Nexo restoration evidence ca3fcc7.

## Native archive and GPU benchmark report — 2026-11-23

Owner900s/max-quality/cost/size/local-report requirements support the bounded
CPU-only FE-003-native-depth-archive. Local decisions:1024native rays, existing
overlap/edge/median fusion, FP32 fused depth with contributor count, original RGB
reference and lossless gzip. This changes the stored representation; it does not
retain all nine neural predictions/normals/textures or establish temporal accuracy.
Geometry implementation remains Rust CLI; Python adapts NPZ/codecs/reporting.
Native-grid and byte roundtrip evidence, isolated CPU timing and nominal25fps
projection are in docs/audits/2026-11-23-native-depth-archive.md and adjacent JSON.
No new external dependency, GPU run, precision reduction or source modification.

Static browser evidence/manifest/publication receipt:
docs/audits/2026-11-23-gpu-benchmark-publication.md. Nexo receipt2a5b1c3 reports
five allowlisted files published under Fútbol; Chromium rendering checks are from
this project. Neither structural/browser checks nor measured resource feasibility
constitute owner acceptance of3D accuracy or completion of the requested900s.

## Photograph background,3D actors and500MB target — 2026-11-23

Direct owner correction: keep about1% of the52GB forecast and store background
photos adjusted to angle,3D only for players/ball/goals. This overrides dense
background archival as production direction. Contract FE-004-photo-background-
sparse-actors:500MB derived total target, bounded75frame pilot, visible surfaces,
quantized temporal data/photo layer and explicit assisted-segmentation limits.
Upright body surfaces with15cm neural relief, grounded ball, approximate goals,
RGB332 and camera path are local experimental choices, not source ground truth.

External API source retrieved2026-11-23:
https://docs.opencv.org/4.13.0/d8/d83/tutorial_py_grabcut.html, rectangle/mask init,
foreground/background labels and manual corrections.4.x redirected to4.13.0;
installed4.14.0 exercised locally. GrabCut alone does not imply shadow/identity
accuracy. Reuses documented DIS flow and existing pinned GPU1500s geometry.
Codec/projection unit checks, real motion decode and browser/video evidence:
docs/audits/2026-11-23-photo-actors.md and adjacent JSON. Published static previews
through Nexo770f64a, not raw geometry.947295B measured package and223757909B
nominal full-duration forecast are distinct;900s conversion remains pending.

## Full900s delivery and player retention — 2026-11-23

Owner at01:49ART accepts1GB and explicitly requests the complete fifteen minutes,
reporting vanished players in FE-004. FE-005-full-fifteen-minute-visible-players
supersedes its500MB budget and tiny-demo scope. Retain source player pixels when
segmentation/3D is uncertain; no hue/alpha erasure as a quality shortcut. Full CUDA
detector pass uses existing checkpoint75b09c…7fffaf, pinned installedUltralytics,
three calibrated views,2Hz/900s, one queued<=3600s attempt within unchanged quotas.
CPU-only model load peak837419008B; RAM1.4GiB remains an explicit estimate.
Authorized config directories must exist before importingUltralytics to prevent
its forbidden automatic /tmp fallback. Source and original media unchanged.

## Full-window detector and streaming delivery evidence — 2026-11-23

FE-005 implements the owner's complete900s/player-retention/1GB requirements.
Nexo completed the detector v2 at runtime revisionff54a19fbf4a1f75ee11e46a4c0f0660be9a86bd:
1800instants,5400views,222.6349s wall,1809707008B peakRSS,796MiB observed process
VRAM and8.14496Wh sampled board energy. The earlier1.4GiB estimate is superseded
by measured failure and separate2.25GiB declared v2; temporaryHigh3.25 restored
to2/4/1. Nexo073b725 preserves independent receipt/restoration evidence. These
are execution measurements, not identity/ball/geometry accuracy.

Binary-pipe correction and500frame validation are local implementation evidence
in docs/audits/2026-11-23-full-export-pipe.md. Complete-video report/browser checks
derive from FE-005, without a new external dependency. Approximate upright RGB
surfaces, source-photo fallback and8cm movement are local design decisions; no
claim of closed-body reconstruction, per-frame neural depth or shadow removal.

Nexo's isolated large-MP4 patch0317d295430f120a1b5943d9f2fea6eb46b9b7fc2c8dc5a60c98d8aaf601e058
on base073b725 was reviewed by this coordinator;31tests attributed to Nexo, no
additional model/agent. Commit89e83dc closes its feature; the contract is
metodologia-ia/specs/project-file-browser/large-mp4-streaming.md. Explicit group/
name/bytes/SHA,0400 copies,750MB ceiling, bounded streaming and unchanged auth/
TLS/CSP/general8MiB are publication requirements. Feature review does not prove
the eventual full-video manifest, playback, transport checks or human acceptance.

## Simultaneous top view, schematic3D and formation structure — 2026-11-23

Owner feedback at09:52ART rejects the FE-005 movie as a useful3D demonstration and
requests a simultaneous vertical view of both teams and formation analysis as a
possible indicator of good plays. TA-001-synchronized-team-structure is the bounded
contract: cached full900s, genuine orbitable schematic geometry plus synchronized
video/top view, provisional teams/unknowns, descriptive spatial metrics and gated
review candidates. This is not authority for new reviewers or unqueued CUDA.

Research sources retrieved2026-11-23: Somers et al., SoccerNet Game State
Reconstruction, CVPRW2024 pp3293–3305,
https://openaccess.thecvf.com/content/CVPR2024W/CVsports/html/Somers_SoccerNet_Game_State_Reconstruction_End-to-End_Athlete_Tracking_and_Identification_on_CVPRW_2024_paper.html
and https://www.soccer-net.org/tasks/game-state-reconstruction support localization/
team affiliation on a minimap and explicit evaluation, not compatibility/accuracy
on amateur fisheye. Reuses the already cataloged SoccerNet source; no new model.
Fernandez and Bornn, Wide Open Spaces2018, sections2–3,
https://static.capabiliaserver.com/frontend/clients/barca/wp/wp-content/uploads/2018/05/Wide-Open-Spaces.pdf
supports studying off-ball space creation; its model includes player movement,
ball location and spatial value. Position geometry alone does not reproduce that
model or establish predictive success. These are research references, not standards.

Local design decisions: cached foot/source-box observations, torso color evidence
in calibrated detector views, neutral uncertain teams, generic anonymous bodies,
Rust-only tracking/descriptors, graphical views of the same timeline. Reported
kickoff1080s comes from the existing owner roster, not new automatic detection.
Court dimensions inherit the existing approximate calibration. Geometric teammate
links with1m opponent clearance/2..12m length and exact5+5coverage gating are local
heuristics, not learned pass/goal probabilities. No reliable ball/possession claim.

## Return to accepted consensus and illustration — 2026-11-23

Owner14:05–14:07ART rejects replacing the prior illustration/consensus with stick
players, reiterates shadow removal and reports incorrect player interpretation.
Owner thinks one green-shirt player is on black; confidence is provisional, no
identity or universal green-pixel classification implied. FE-006 freezes the
accepted optical-sweep consensus and fluid-gameplay illustration as the baseline;
schematic/top-view diagnostics cannot replace that visual deliverable.

Existing source100frames938.003..941.964 and eight consensus keys are reused;
this is a pre-kickoff corrective regression, not a new full900s result. Original
camera/style/current-RGB/depth references remain the comparison controls. Only
explicit ground-shadow changes may affect RGB/range, with protected bodies/ball.
Prior MOG2 fixture was incomplete and not integrated into the illustration; its
small protected-pixel check was not proof of whole-match shadow removal.

Official model documentation retrieved2026-11-23:
https://docs.ultralytics.com/models/yolov8 and official assets release
https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n-seg.pt.
The COCO instance-segmentation checkpoint is auxiliary person protection, not a
new3D/player representation. Download7071756B, SHAa7cd8f929e1903d78a12a48efecab430209f18dc46cb96c3599a5980c63c423c;
existing Ultralytics runtime/AGPL-3.0, no package installation. No pretrained
mask/shadow accuracy on this footage is assumed. A new queued profile/lock/contract
is required beforeCUDA; no previous receipt or one-attempt allowance is reset.

## Interactive accepted consensus and owner team corrections — 2026-11-23

Authority: owner message in this session: yellow-shirt player belongs to Negro;
another female player belongs to Negro but is unidentified; ten active players,
five per team, is the consistency check. The owner reiterates that an MP4 does
not satisfy the requested interactive3D. FE-007 records this correction; the
appearance-feedback JSON retains observations independently of unknown tracks.
Green-to-Negro remains tentative. The rejected TA-001 assignments are not reused.

Implementation evidence, not a new standard: accepted replay cache SHA256
296829396f76cbbfe23511c2d960f876cc67cae054c8a7eddbf2d7c7826ba686,
FE-006 protected color-only shadow adapter, existing Rust replay depth/triangle
rules, pinned Three/Orbit r128. Local design:256-square sampling of the existing
512-square ray grid, same1.15 range-ratio boundary rejection,100 indexed meshes
in25 four-frame chunks, current512-square illustrated source texture, one fixed
scale/reference and independently orbitable client camera. No new inference,
metric claim, hidden-surface reconstruction or validated team identification.
Checks and measured limitations: docs/audits/2026-11-23-interactive-consensus.md.

## Standing connected players across900s — 2026-11-23

Owner20:36ART requests joined bodies/limbs, standing contact, no body/shadow floor duplicates, and the complete900s window. FE-008 separates static photographic background, body segmentation/pose and standing visible surfaces; FE-007 mixed-scene geometry is not a complete900s result. Source: current owner turn; authority: explicit project requirement.
Official Ultralytics pose/model docs retrieved2026-11-23, https://docs.ultralytics.com/tasks/pose and https://docs.ultralytics.com/models/yolov8, support17-keypoint pose task availability, not accuracy on this camera. Official v8.3.0/yolov8n-pose.pt6832633B, SHA c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212; existing AGPL/runtime.
Liu etal., CVPR2023, What You Can Reconstruct From a Shadow, https://openaccess.thecvf.com/content/CVPR2023/papers/Liu_What_You_Can_Reconstruct_From_a_Shadow_CVPR_2023_paper.pdf supports shadow image-formation constraints with a light/ground model; it does not calibrate these unknown lights.
Local decisions: observed ankles/contact and vertical connected image-derived silhouettes, separate shadow diagnostic; corrected three-view segmentation+pose at4500instants/5Hz over cached900s appearance, native source index/PTS retained. No generic body replacement, hidden-back observation claim or forced team assignment. New queued single-attempt contract and pinned runtime; resources remain measured, not guaranteed.

## Independent3D quality critic and corrected full-window model framing — 2026-11-23

Authority: owner explicitly requests a reconstruction/scanning critic because ghosts and incomplete anatomy persist. Role and independent findings are recorded in .agents/roles/reconstruction-3d-review.md and docs/audits/2026-11-23-standing-independent-review.md. Review rejected v1; technical completion is not visual acceptance.
Local decisions: six world-up-leveled views with explicit matrices; CPUreticle6480/6480source-complete body samples covered (246sourcepartial). Check_standing_coverage.py is reproducible local evidence, not a continuous-anatomy guarantee. V2uses officialv8.3.0 YOLOv8s-seg.pt SHA0bac0770b55e5eb5b76a61bc535673288dcec36c2bc0cd25ee0d584c632f3413 and YOLOv8s-pose.pt SHA234314cd8baf62616791aceb9ea6ad5c19f26cf6c0d8f3a1bfce1e23b186cfb3, resolution1280. Existing AGPL/runtime; small-capacity upgrade, no library install. Source release https://github.com/ultralytics/assets/releases/tag/v8.3.0, retrieved2026-11-23.
Primary alternatives cataloged by the reviewer (not installed or compatibility-verified): VideoPose3D official https://github.com/facebookresearch/VideoPose3D/blob/main/INFERENCE.md for temporal3Djoint lifting; PIFu official https://github.com/shunsukesaito/PIFu for textured human surfaces. Neither establishes6GB feasibility or amateur-fisheye accuracy. These sources support future experimental alternatives, not a claim that2.5Dextrusion is a recovered human scan.

## Anatomical body prior and failed motion fit — 2026-11-23

Authority: owner's connected human bodies/four limbs/standing request and explicit independent reconstruction/scanning reviewer. FE-009 is a three-key CPUvolume/motion pilot; it does not replace the900s requirement or prove satisfactory reconstruction.
Primary model source: official facebookresearch/MHR v1.2.0 release https://github.com/facebookresearch/MHR/releases/tag/v1.2.0, code revision ff84eb4e163acf08dee733da475a43c3254a9233, retrieved2026-11-23. Native Torch LOD1 rig/surface supports a parameterized human prior, not image-derived identity or scanned hidden anatomy. LOD1 archive24270756B/SHA2ce8cb91de90873ec80813a0c587344738496819ba3f09fefbc5393c40dc6e2e; extracted692136722B/SHAc49cbd7cb05938c9c650b8f52a267769b23eb3a901c4eba272a66336eedebef4. Apache2license retained with assets/report.
Local decisions: neutral45shape values, linear skinning without pose correctives, confident COCOjoint fit, hard official joint bounds, approximate inherited calibration and foot support, fixed shape/scale over3pose keys/75interpolated frames. RGB experimental, no self-occlusion visibility guarantee. Standing-prior spine/ankle ablation was tested and rejected as an overall improvement. These choices are not external standards or proof of observed human volume.
Independent rendered-result review permits a critical volume demonstration only, rejects posture/support/contour acceptance and900s rollout. See docs/audits/2026-11-23-mhr-volume-motion.md for exact files/hashes, checks and failed goals. Functional browser/topology checks do not establish motion fidelity, balance or lack of body intersections.

## Feet, temporal continuity and visible ball — 2026-11-23/24

Authority: owner's23:48/23:49ART feedback: vanishing/rigid players, feet missing, ball invisible; temporal averaging suggested and explicit demand for reviewer to catch these errors. FE-010 treats those as joint scene checks, not a change to the900s goal. Independent critic continues the previously owner-requested task, no new reviewer/model launch.
Implementation evidence: original ankle+4row/tube/pose-box pruning, one-frame-only tracking and missing ball renderer; existing worker's44696class0candidates are not verified balls. Local decisions: observed shoe-region retention, bounded short-gap memory with ambiguity/overlap rejection, three-sample position average, bidirectional OpenCVflow and matching RGB/mask samples. Installed OpenCV4.14.0API supplies flow, not an external accuracy standard. No new weights/CUDA/runtime installation.
Ball source-checked fixture450..451.4s uses two seed points and local image candidates; only eight contrast-reviewed frames may be published. Independent review found drift onto a boot in453.6/454s; preserved candidate metrics are corrected in interpretation, not treated as validated observations. Ground-plane display marker does not estimate height. Audit docs/audits/2026-11-24-feet-continuity-ball.{md,json} records source/output/code hashes, CPUmeasurements and functional checks separately from failed full-scene acceptance. Reviewer permits critical partial comparison only, not complete feet/identity/anatomy/900s rollout.

## Match 38441618 preservation and teams — 2026-12-01

- **Owner request, 2026-12-01:** archive player 38441618 ("el partido de ayer",
  new venue EL POLI / Cancha 7 - F5) and record the owner's ⚫/⚪ teams; shirts
  were not necessarily light versus dark. Spec docs/specs/archive-38441618.md,
  roster docs/rosters/38441618.json, audit docs/audits/2026-12-01-match-38441618.md.
- Implementation evidence: cli.original_urls/playlist_url/probe and
  catalog.parse_page_metadata/FIELDS at 32cab6b via the task-local worker
  reused from archive-37966912. Source is 1920x1080, a different camera format
  from Cancha 3; prior lens/pose calibrations are not carried over.

## Key-play summary attempt (HL-003) — 2026-12-02

- **Owner request, 2026-12-02:** attempt a match summary identifying key plays for
  38441618; tentative tags in the viewer for owner correction before any decision;
  no fisheye correction on this camera, upscaling possibly later.
- Implementation evidence: experiments/audio_candidates.py band energy, OpenCV
  4.14.0 frame difference in experiments/play_motion.py, fusion and tag rules in
  experiments/key_plays.py. Zones and weights are local decisions on this match,
  not a holdout. Spec docs/specs/HL-003-key-plays-summary.md.

## Owner marks as training data (HL-004) — 2026-12-10

- **Owner request, 2026-12-10:** manual marks should serve to train a model; resume
  upscaled match videos and summaries (3D optional). Also: push pending work and use
  home.agents paths in AGENTS.md.
- Local design decisions: exhaustive marking inside closed review spans gives unbiased
  negatives; rejected proposals are kept but flagged as biased; label windows ±3 s
  positive, >10 s negative; minimum 2 matches, 20 review minutes, 10 goal marks before
  metrics. Baseline uses audio only, NumPy logistic model, leave-one-match-out, compared
  with an audio z-score. Spec docs/specs/HL-004-owner-labels-for-training.md.
