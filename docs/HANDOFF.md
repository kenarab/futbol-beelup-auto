# Session handoff — 2026-10-26

For Claude Code or another agent. Owner U22 explicitly requested closure and a
handoff, planning to resume in the coming days. **Stop experiment work here.**
This document does not authorize new jobs, model calls, downloads or publication.
No background continuation or scheduled experiment was created for this closure.

## Start here when the owner resumes

1. Read the current project/user AGENTS.md and this handoff. Inspect Git status;
   preserve unrelated changes and staging. Last implementation/result revision
   before this documentary closure: `95969b5`.
2. Review the owner's feedback on the published version 2 videos. Visual quality
   and temporal stability are still pending; HTTP delivery is not acceptance.
3. Define the next bounded slice in a spec before implementation. The selected
   path is central Pannini projection, then native Real-ESRGAN x2plus.
4. Before another GPU job, read Nexo's current dispatcher contract, obtain a new
   reviewed profile pinned to a clean tracked HEAD, then submit through its queue.
   Both existing profiles below have consumed their single approved attempt.

## Workspace and operation

- Project: `~/home.codex/git/futbol-beelup-auto` (`home.codex` aliases
  `home.agents`). Keep project work/data inside `~/home.codex`.
- Load the ignored `.env`; configured `FUTBOL_DATA_DIR` is
  `~/home.codex/data/futbol-data`. Never commit `.env`, credentials, media or models.
- All temporary files, staging, caches and transient logs: `~/home.codex/tmp`.
  Set `TMPDIR`, `TMP`, `TEMP` and `npm_config_cache` there before tools; use
  `PYTHONDONTWRITEBYTECODE=1`. Do not change HOME/CODEX_HOME or use `/tmp`/`/root`.
- Preserve originals, source order, hashes and PTS. Distinguish recording clock
  from verified kickoff. Do not raise resource limits or bypass queue admission.
- Use atomic commits with explicit staging. Independent reviews were previously
  authorized; this handoff launches none. Default to no subagents; count the
  coordinator toward the project limit of two if reviews are requested again.
- Refer to the coordinator as `@agente_coordinador`. Fable was accessed through
  Claude Code, not a collaboration model alias. Historical resolved review model
  was `claude-fable-5-1`; Astra was `gpt-6-astra`. Do not silently substitute IDs.
  See [review provenance](audits/2026-10-25-sdd-review.md) and current launcher rules
  before another authorized invocation; historical CLI alone is not permission.
- No quota-reading tool was available in the closing session. On resumption,
  check if one is available and apply AGENTS.md thresholds; do not invent values.

## Published reports and selected processing path

Private viewer: <https://192.168.1.99:8870/>, grouped by project under Fútbol.
Credentials remain private; none are included here.

| Report | URL | State |
| --- | --- | --- |
| Version 2 moving examples | <https://192.168.1.99:8870/media/futbol-pannini-roi-video/report.html> | Published; owner visual validation pending |
| Three operation orders, still images | <https://192.168.1.99:8870/media/futbol-pannini-roi-order/results.html> | Published; comparison/reference |

Owner selected Pannini and then version 2. The still comparison measured:

| Operation order | Mean seconds/image | Interpretation |
| --- | ---: | --- |
| Full Pannini → x2plus → crop | 1.599 | Same decoded pixels as version 2 on all three stills |
| Central Pannini tile support → x2plus | 0.627 | Version 2, about 2.55 times less pipeline time in this pilot |
| Raw-source crop → x2plus → Pannini | 0.389 | Faster, different edges/texture; no objective quality winner established |

The user prefers version 2 over the fastest path. Do not describe this preference
as proof of true recovered detail. Projection uses provisional lens f363,
center512 and the prior gravity basis, Pannini d1, global1280x720/FOV138/cy100;
ROI x320/y140/w640/h360, native output1280x720 after2x. It is a fixed viewport,
not ball following or physical camera calibration.

OpenCV reads/writes images and enlarges the non-neural Lanczos reference. CPU
builds maps and assembles tiles. Actual projection is PyTorch CUDA FP32 bicubic
grid_sample; x2plus is CUDA0 FP16, native2x, batch1, core256/context32 with global
tile anchoring. Video H264 CRF16/yuv420p encoding uses CPU libx264. No temporal
network or stabilization is applied, so inspect flicker, seams and moving edges.

## Completed moving pilot

First complete match35379808, recorded14 September2026. Three50-frame intervals
near recording labels20:20,20:25 and20:29:30. Actual source PTS ranges:
900.480–902.440,1200.640–1202.601,1470.647–1472.588 seconds.

- 150 frames total; six silent1280x720 MP4s, each50 frames at25fps/2seconds:
  version2 plus Pannini/Lanczos reference for each interval.
- Source is VFR; every extracted source PTS is preserved. Viewing exports are
  normalized to25fps. First/last lossless PNGs and aligned details are available.
- Worker115.894s; mean geometry/SR pipeline0.639162s/frame; queue wait2.573s;
  admission-to-terminal119.728s. These are different timing scopes.
- Main-process peak RSS1330076KiB excludes encoder children; CUDA allocator
  peak reserved505413632B excludes other driver/context memory. No full-match
  throughput or whole-scope peak-resource claim follows from these counters.
- Four CPU worker regressions/preflight passed before submission; two report
  contract regressions passed afterward. Six videos passed format/rate/count/
  duration checks and full decoded counts of50 frames each. Eighteen raw outputs
  match worker hashes. Astra reviewed worker corrections, content and registry.
- 22 published assets verified by HTTPS hash, six MP4 ranges206, auth401 and
  unknown404; old report remained200. No user visual acceptance yet.

Authoritative evidence: [video spec](specs/pannini-roi-video-pilot.md),
[video result](audits/2026-10-25-pannini-roi-video-result.md) and its adjacent JSON;
[still result](audits/2026-10-25-pannini-roi-order-result.md) and adjacent JSON.
Reuse unchanged evidence rather than rerunning tests/inference on resume.

Under `$FUTBOL_DATA_DIR`:

```text
models/upscale/RealESRGAN_x2plus.pth
models/football/                         official/local source hashes in sources.json
outputs/pannini-roi-video-inputs-20261025-35379808/inputs.json
outputs/pannini-roi-video-20261025-35379808/pannini-roi-video-20261025-v1/run.json
outputs/pannini-roi-video-report-20261025-35379808/report.html
outputs/pannini-roi-order-20261025-35379808/pannini-roi-order-20261025-v1/run.json
```

x2plus SHA256:
`49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb`.
Locked runtime reference: `experiments/configs/pannini-roi-environment.json`;
it uses existing packages under `~/home.codex/tmp/upscale-pilot-20261025/packages`.
Do not clean that directory or silently reinstall/change versions. If unavailable,
document drift and establish a new reproducible environment before another run.

Code: `experiments/pannini_roi_video.py`, `prepare_pannini_video_inputs.py`,
`build_pannini_video_report.py`, corresponding tests and fixed configs. They are
bounded experiment workers, not general whole-match commands. `--check` is CPU
validation; invoking inference directly is prohibited by the queue contract.

## Nexo state and closure

At closure, official status confirmed both requests `completed`, exit0:

- `futbol-beelup-auto:pannini-roi-order-20261025-v1`, profile
  `futbol-pannini-roi-order-v1`, one attempt consumed.
- `futbol-beelup-auto:pannini-roi-video-20261025-v1`, profile
  `futbol-pannini-roi-video-v1`, one attempt consumed. Input revision
  `8e80c88e0bd995817226694ab8e5d46d51747694`, Nexo registration `b854a34`.

No own active request remained. No new job was submitted for this handoff.
Nexo owns the dispatcher: sibling `metodologia-ia/docs/gpu-dispatcher.md` and
`ops/gpu-dispatcher.py` define submit/status/cancel. Revalidate the live contract
on resume; a memory-quota wrapper alone is not a GPU dispatcher.

Publication commits in Nexo: `55da647` (still results), `f0bad5e` (moving examples).
Only its media registry/spec changed; one coordinated project-files restart per
delivery. Do not restart the coordinator or modify sibling services on resume
without scoped authorization. Nexo received the final delivery notice.

Untracked `docs/nexo-monitoring-2026-10-25.md` is a preserved Nexo-owned notice.
Its statement that the GPU queue is specification-only is historical: later
registered executions above supersede it. Do not delete/stage it to clean Git or
treat its monitoring-installation status as current infrastructure evidence.

Project commits: `8e80c88` worker/spec/tests, `768d9e4` report validation hardening,
`95969b5` results/publication evidence. No commits were rewritten.

## Remaining product work and known limitations

- First priority on resume: owner visual review of version2 moving examples.
  Longer footage, moving ROI/ball tracking and further geometry need bounded
  specs and new queue profiles; no hour-long job is pending in the dispatcher.
- Earlier rejected ten-minute render was stopped, not completed. It consumed
  5958.13s and left42 finalized10s chunks (420 source seconds); preserve partials.
  See [stop evidence](audits/2026-10-25-fisheye-rejection-and-queue.md). Do not revive
  its completion reporter or confuse historical one-hour wide/local intent with
  an active approved queue request.
- Match37078942 (19 October2026) remains incomplete: original `013.mp4` missing,
  interval21:05–21:10;15 originals preserved, excluded from completed catalog.
  See [archive evidence](audits/2026-10-25-match-37078942.md). Do not fill the gap
  synthetically or label the download complete.
- A detector baseline already ran on match36058628, interval1800–1810s,80 samples
  per detector. Player/ball execution succeeded, but ball false positives and
  role errors prevent semantic conclusions. Three Roboflow checkpoints and
  SigLIP are downloaded (about1.23GB total). A local vision-model admission was
  rejected before inference; do not describe it as measured model failure or
  increase quotas. See [detector evidence](audits/2026-10-25-football-detectors.md)
  and [next-event spec](specs/football-event-pilot.md). Expansion awaits visual
  upscaling review. Do not repeat the obsolete quota-only GPU launch command.
- No confirmed owner identity, goal tally, passes, saves or best-play extraction.
  Owner hints: often blue shirt, sometimes headband, green/pink boots, blue socks,
  black shorts/gray jogging pants. Sometimes goalkeeper, strongest interest in
  dribbles/passes/shots too. White versus dark/colored teams; Argentina jersey
  can count as white. Nickname/team rosters remain to be supplied.
- Future desired outputs: match score and best plays, separate personal plays,
  goals and saves, goal/play replays in summaries, warm-up versus kickoff labels.
  Object checkpoints do not directly detect these temporal football events.
- Group reports by project and retain existing URLs. Owner may later remove
  obsolete reports; nothing was deleted as part of closure.

Closing validation is documentary: `git diff --check`, explicit staged-path
review, local atomic commit and the read-only queue status above. No fresh model,
GPU, hosted review or service reload belongs to this handoff.
