# SDD and exploratory review evidence — 2026-10-25

Authority: U6/U7 in `docs/SPECIFICATIONS.md`. Base application revision:
`3e35fd295340e9a0bdcc14feec9254c67f59b7b5`. This documentation work preserves
pre-existing archive/audit changes and does not activate Agetor or a new service.

## Actual review

Requested model: Astra. Resolved model: `gpt-6-astra`, effort `high` as in the
existing video profile. One read-only collaboration review ran with no edits,
GPU work, downloads, commits or further delegation. Coordinator plus reviewer
respected the two-active-AI limit. No quota measurement tool was available.

Reviewed initial SHA-256 revisions, all under `docs/specs/`:

| File | SHA-256 |
| --- | --- |
| README.md | 7772bcb1d4884a2499df229914903cc86ce01d81bb4d2394339a287cde4e5f7b |
| UP-001-local-upscaling.md | ae94a59974773888f4889338132ed9a22f644ef37aba3f148e89b9dcc2381575 |
| HL-001-match-and-personal-highlights.md | 2f6daa8f2e85e98dda60784b075341ffa69a8233b5d87282412ff946de0d0d58 |
| RP-001-highlight-replays.md | 0852c3e67c67f8e54b0984ffe36287965b888ae09c09f0ffb5671ff5cf1e9861 |
| MA-001-exploratory-review-workflow.md | 0f005b55563b3fa60ff924a7dae1f23b82969ca1d7cfdd0456135338743e2135 |

## Findings and coordinator disposition

1. UP timing: source FPS, two-second and sixty-frame limits could conflict;
   equal counts do not prove sync. Added source PTS/time-base inspection,
   explicit recorded 25-FPS normalization, identical sequence/audio and 0.04 s
   duration/sync tolerance.
2. UP tiling/crops: core/context and coordinate mappings were ambiguous. Defined
   256-source-pixel cores, clipped 32-source-pixel context, scaled context removal,
   CPU native-scale assembly then resampling, non-divisible-shape verification,
   and common frame/crop coordinates.
3. UP limits: clarified aggregate ten-minute inference and fifteen-minute whole
   process timeout, cancellation owner, 4096×4096 native CPU assembly limit,
   one GPU frame and explicit OOM/timeout stop without retry/fallback.
4. Score: separated archive from reviewed coverage; video-confirmed score needs
   exhaustive target review and resolved scoring teams. Added missing fixtures.
5. Personal events: explicit participant roles and scoring-team attribution,
   including own goals and goals against the owner, replace generic involvement.
6. Reported score: preserve independent reported/observed values and provenance;
   show disagreement rather than overwriting either value.
7. Replays: added half-open intervals, rational time bases, CFR/VFR mapping,
   one-frame duration tolerance and silence covering replay output time. Require
   a next-play audio-marker test after a replay.
8. Workflow: a need for review permits proposing it, not launching it. Independent
   launches still require explicit user authorization.

All eight findings were addressed by the coordinator in the specs. There was no
second independent review; these dispositions are not an Astra approval of the
amended text or runtime results. UP-001 is ready for its explicitly authorized
bounded experiment. HL-001/RP-001 remain designs awaiting implementation and
labeled evidence. MA-001 remains exploratory.

Fable initially had no resolved ID in project profiles or the collaboration
model list. The user subsequently specified the `claude` Bash command; see the
completed follow-up review below. No substitute model was launched.

## Fable review after user clarification

Claude Code 2.1.308 help exposes the `fable` alias. One Bash invocation used
`claude --print --model fable --output-format json --tools "" --safe-mode
--no-session-persistence --setting-sources "" --permission-mode plan
--permission-prompts none --strict-mcp-config --mcp-config '{"mcpServers":{}}'
--disable-slash-commands`, with its explicit debug file under the task scratch
directory. Its completed result reports `claude-fable-5-1`, exit 0, no error.
Astra had already finished, respecting the two-active-AI limit.

The review covered amended specs from commit `610fcf7`, not the initial Astra
drafts. Exact reviewed hashes and prompt/result remain in
`~/home.codex/tmp/upscale-pilot-20261025/fable-review-input.json`,
`fable-review-prompt.txt` and `fable-review.json`. Fable found no pilot blocker
and recommended seven tightenings, all accepted by the coordinator:

1. Pin general-model denoise strength 1.0; no wdn weights or automatic downloads.
2. Encode common AAC once, then stream-copy/compare its payload in all exports.
   Keep video/container tolerance separate from AAC priming metadata.
3. Fix libx264 CRF 18, preset fast, yuv420p, common explicit BT.709 conversion,
   Lanczos4 resampling and pre-encode crops; label any assumed source matrix.
4. Non-divisible-shape coverage uses a small synthetic offline fixture.
5. Run compact before x2plus and retain per-variant completion/failure status.
6. Anchor HL intervals to file hash, stream and rational PTS, preserving gaps.
7. Replays must remain inside one contiguous covered interval and retain editor/
   reviewer provenance.

Fable requested no further review cycle. These are coordinator dispositions;
neither review claims measured video quality or approval of a later runtime diff.

## Verification and integration limits

`git diff --check` passed for documentation changes. Existing role/profile
definitions were inspected; no runtime adapter configuration was changed or
applied. Adding AGENTS guidance changes embedded instruction inputs: any future
Agetor launch must re-plan/review the resulting profile drift rather than assume
installed profiles are synchronized. No unchanged runtime tests or video jobs
were rerun for this documentation slice. Independent implementation/evidence
belongs in a separate commit.
