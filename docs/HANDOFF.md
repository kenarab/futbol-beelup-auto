# Handoff for Claude — 2026-11-19

Owner request: “pasaje a claude”. This is a documentary transfer, not a request
to launch Claude, another reviewer, a download, a service or a GPU experiment.
The October handoff is superseded by this snapshot; its full text remains in
Git at2ff255b. Latest completed task before this closure:00536ac.

## New request for Claude: local3D reconstruction

Read [FE-003](specs/FE-003-local-3d-reconstruction.md) first, including the owner's
clarification: moving/turning players can provide different relative body views,
while a virtual pan over one frame adds no camera baseline. The SPEC compares
original, rectilinear and Pannini inputs and separates scene geometry from later
body reconstruction. Candidate local weights are pinned (MoGe2 Small140.6MB,
DA3 Small137.2MB); neither was downloaded/installed/run. Larger/other alternatives,
license distinctions, proposed budgets and acceptance checks are documented.

The owner requested the SPEC and its transfer to Claude, not execution in this
session. No new agent/model/service was launched. This is the latest requested
design task; the rest of this handoff preserves the previous project state.

## Read first and preserve the worktree

Read current AGENTS.md, this document, docs/SPECIFICATIONS.md and the relevant
spec before acting. Follow the owner's next instruction; FE-003 specifies the new experiment idea
without launching it. Project coordinator: @agente_coordinador.

The checkout intentionally has pre-existing uncommitted work. Do not reset,
stash, clean, overwrite or commit it merely to make a GPU profile admissible.
This transfer changes only HANDOFF.md, its README link and its source mapping.

Existing tracked edits, present before transfer:

```text
docs/SPECIFICATIONS.md                 earlier U27/U28 sections, not this transfer
docs/audits/2026-11-04-fisheye-lines.md
docs/rosters/37434351.json
docs/specs/FE-001-fisheye-correction.md
docs/specs/HL-002-candidates-viewer-and-zoom.md
docs/specs/README.md
experiments/configs/lens-cancha3.json
experiments/configs/lens-lines-cancha3.json
experiments/fisheye_metric_fit.py
experiments/match_viewer.html
experiments/match_viewer.py
experiments/test_match_viewer.py
```

Existing untracked files to preserve:

```text
docs/nexo-monitoring-2026-10-25.md
docs/specs/FE-002-isometric-view.md
experiments/iso_view.py
experiments/kickoff_candidates.py
experiments/match_analysis.py
experiments/test_fisheye_metric_fit.py
experiments/test_iso_view.py
experiments/test_kickoff_candidates.py
```

These are working changes, not a fresh reviewed/committed release. Inspect their
own specs and evidence before continuing. No implementation tests were rerun for
this transfer. No quota-reading tool is available here; do not invent percentages.

## Latest completed archive

Match37966912, recording16 November2026,20:00–21:20,
DISTRITO FUTBOL RACKET / Cancha3:

- Downloaded16/16 originals unchanged, combined4802.432s (80m02.432s),1024x1024
  H264 with AAC. No filename-boundary or playlist-offset gaps.
- Full combined video/audio decode passed on17 November;17 media SHA256 records
  preserved. No need to download or decode unchanged media again.
- Registered exactly once in the dated catalog, commit00536ac. On19 November,
  read-only checks confirmed archive-status complete,16 parts, no missing parts,
  decode exit0 and the matching catalog row. Hashes/decode were not rerun.
- Blanco: Nico, Ale 🕷️, Dai, Solcis, Lian 🌀.
- Negro: Pini, Marto, Nano, Fel, Javi.
- White-team shirts were mixed; light blue may resemble opposing dark blue.
  Team membership comes from the owner, not a color classifier. Ale is
  owner_implied; no visible player track is identified. No result/kickoff inferred.

Read [archive spec](specs/archive-37966912.md),
[result evidence](audits/2026-11-17-match-37966912.md) and adjacent JSON,
[roster](rosters/37966912.json). Archive:
`$FUTBOL_DATA_DIR/matches/37966912/`, with originals/, match.mp4, source.m3u8,
page-metadata.json, continuity.json, preservation.json, archive-status.json and
roster.json. Catalog: `$FUTBOL_DATA_DIR/matches.csv`.

Older match37078942 remains incomplete in the last recorded evidence: missing
013.mp4,21:05–21:10,15/16 originals. Do not label it complete or fabricate the gap.
See [archive audit](audits/2026-10-25-match-37078942.md). Not rechecked today.
Match37434351 is2 November2026; its roster and viewer work are separate from
37966912. The owner's minute18 kickoff and approximate10–7 report apply to
37434351 only; do not carry those claims to the new match.

## Current camera and viewer work

Read [HL-002](specs/HL-002-candidates-viewer-and-zoom.md),
[FE-001](specs/FE-001-fisheye-correction.md),
[FE-002](specs/FE-002-isometric-view.md) and the working
[geometry audit](audits/2026-11-04-fisheye-lines.md).

The latest November work is newer than the October Pannini experiments. It
includes an OpenCV fisheye model and joint lens/pose fit using owner-confirmed
painted marks and approximate dimensions. The working audit adopts camera
height4m, lens f421.83/k1-0.0778 and center from the image circle; residuals and
by-eye physical dimensions remain limitations. Do not silently replace October
pilot geometry or describe this as independently calibrated ground truth.

The viewer has optional fisheye correction, manual notes/candidate review,
player selection, hotkeys, configurable playback context and score display work.
Its entrypoint is experiments/match_viewer.py, default127.0.0.1:8871, rosters
under docs/rosters. This is distinct from Nexo's report viewer on8870.
Do not start/restart it just to hand off. Browser behavior still requires owner
review; server/unit checks do not prove rendered geometry or event quality.

CPU candidates: audio, foreground motion and center formation after a lull.
They are unvalidated proposals, not confirmed goals. HL-002 requires owner labels,
continuous review of at least20minutes for missed events, and a separate holdout
match before claiming accuracy. Current thresholds were adjusted on37434351.

The isometric exercise is CPU only, placing foreground cards at estimated feet;
merged/lost/spurious players and jitter are known. Working audit records a30s
927–957s clip at outputs/zoom-37434351/isometrica-1547.mp4,750frames/full decode;
this is prior evidence, not a rerun or new validation by this handoff.

## October x2plus reference and pending product work

Owner selected “version2”: central Pannini tile support, then Real-ESRGAN_x2plus.
Three stills matched full panorama/upscale/crop exactly, with mean0.627s versus
1.599s. Raw crop/upscale/Pannini was faster at0.389s but changes edges/texture;
owner preference does not establish recovered detail.

Completed moving pilot:150frames across three2s clips,115.894s worker time,
0.639162s/frame pipeline, CUDA projection and x2plus on RTX3060. CPU image I/O,
maps, assembly and H264 export. Published examples, not revalidated live today:

- [Moving examples](https://192.168.1.99:8870/media/futbol-pannini-roi-video/report.html)
- [Operation-order stills](https://192.168.1.99:8870/media/futbol-pannini-roi-order/results.html)

See [video evidence](audits/2026-10-25-pannini-roi-video-result.md) and
[still evidence](audits/2026-10-25-pannini-roi-order-result.md). User moving-quality
acceptance remains unrecorded. Locked runtime: experiments/configs/pannini-roi-environment.json;
existing isolated packages are referenced under ~/home.codex/tmp. Do not clean
these caches or silently reinstall if unavailable; record environment drift.

Both historical Nexo profiles futbol-pannini-roi-order-v1 and
futbol-pannini-roi-video-v1 consumed their single attempt, completed exit0. This
is historical evidence, not a fresh live queue check. Every new GPU run needs
Nexo's current contract, a new reviewed profile, clean pinned revision and its
queue; a memory-quota wrapper alone does not grant dispatcher admission.
Do not revive the rejected long render or its completion reporter; see
[stop evidence](audits/2026-10-25-fisheye-rejection-and-queue.md).

A prior player/ball baseline already ran, with false positives and role errors;
[detector audit](audits/2026-10-25-football-detectors.md) explains why these boxes
are not goals/saves or identities. Downloaded football weights/SigLIP remain
under models/football; no new download is required merely to inspect the work.

Future intent: reviewed match result and best plays, separate owner highlights,
goals/saves and replays. No confirmed owner visual identity or automatic score.
Owner appearance hints and nicknames are evidence for annotation, not proof.

## Operating rules for the next agent

- Repo ~/home.codex/git/futbol-beelup-auto; data from ignored .env,
  FUTBOL_DATA_DIR=~/home.codex/data/futbol-data. Preserve originals/source times.
- TMPDIR/TMP/TEMP and npm_config_cache must use ~/home.codex/tmp. Do not use
  /tmp or /root, or change HOME/CODEX_HOME. Credentials/media/weights stay out of Git.
- Apply current escritura-disco skill before output-producing runs: bounded
  buffers and block-level resume; measure write_bytes/syscw. Retain original
  source archives under configured data; follow the experiment-disk rule for
  new campaigns. Do not infer that lower syscall counts reduce written bytes.
- Existing storage.prepare_storage and archive CLI stage some files outside the
  overriding TMP location. The last task used a TMP-local worker to avoid that;
  do not blindly reuse the old command without checking current compliance.
- After downloads verify playlist coverage/clock continuity immediately; report
  any gap first and retry while source survives. Never register partial as complete.
- Daily git fetch origin before remote-based planning, no automatic pull/reset.
  Preserve the dirty worktree and stage explicit paths/hunks; atomic local commits.
- Specs before implementation, source mappings in docs/SPECIFICATIONS.md.
  Reviews/subagents only with explicit launch authorization; historical model
  IDs/authorization are not a mandate to spawn. Do not silently substitute models.
- Start user messages with actual local time and include measured elapsed time
  on long work. Recheck current AGENTS.md rather than treating this as exhaustive.

## Transfer validation

This handoff performed only the daily fetch, local reading, archive-status/catalog
checks, documentation link/whitespace checks and a scoped documentary commit.
No download, inference, model, service, agent or background experiment launched.

Daily fetch result: git fetch origin exit0, FETCH_HEAD timestamp 2026-11-19T03:19:40.269778+00:00;
local HEAD00536ac was32commits ahead and0behind fetched origin/main. No remote
or worktree reconciliation was performed. A failed future fetch is not a refresh.
