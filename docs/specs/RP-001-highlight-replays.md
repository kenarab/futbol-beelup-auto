# RP-001: replays in match and personal summaries

Status: reviewed design; implementation remains deferred, 2026-10-25.
Authority: U7 in `docs/SPECIFICATIONS.md`; initial Astra review/dispositions in
`docs/audits/2026-10-25-sdd-review.md`; subsequent Fable review is recorded there.
Depends on reviewed event selections from HL-001; not yet implemented.

## Requested behavior

A summary can show a selected goal/best play at normal speed followed by a
clearly labeled replay of its decisive interval. Use the same mechanism for
match and personal summaries. Keep the real match result independent of editing.

## Proposed first slice

- Consume a reviewed clip manifest with event ID, source hash, original interval
  and a nested replay interval. Replay must fall inside available source footage.
  It must lie within one contiguous covered interval from HL-001, crossing no
  missing interval. Store who selected/reviewed the replay interval and when.
- Default proposal: one replay per confirmed selected goal; other best plays use
  an explicit per-event replay flag. No replays for rejected/uncertain goals in
  a definitive reel. Exact defaults remain configurable rather than hard-coded
  to every event type.
- Original play uses 1× speed. Replay may use an explicit 0.5× speed, obtained
  by repeating source frames. No generated intermediate frames in the first slice.
  Show `Replay` throughout the replay to avoid presenting it as a second event.
- Preserve original-play audio. Initial slow replay policy: mute replay audio;
  this avoids an unexplained pitch/time change. Record that choice in the edit
  manifest and label replay segments. Music and generated commentary are out of scope.
- Each output segment records its output start/end and source interval, speed,
  event ID and segment type. Viewing transforms/upscaling retain source mappings.
- Intervals are half-open [start, end). Store rational source/output time bases
  and source PTS. First-slice exports normalize to a recorded CFR; round boundaries
  to that frame grid and report the rounding. Replay duration equals selected
  source duration divided by speed within one output frame. For VFR, record the
  PTS-to-CFR mapping rather than treating frame count as elapsed time.
- Muted replay emits silence for its full output duration. Later original-play
  audio starts at the mapped output time, not the original source position.
- Write a separate viewing export; leave the archive, event ledger and catalog
  intact. A repeated goal in the reel must never increment the result.

## Acceptance and verification

Use synthetic audio/video and a reviewed short fixture. A selected confirmed goal
appears once as an event and twice as viewing segments (play plus replay). Verify
the replay label, selected interval and speed, duration mapping, original-play
audio sync, replay mute policy, deterministic event order and source hashes.
Include a play → replay → next-play sequence with a detectable audio marker in
the next play, and a VFR input, to verify synchronization after the replay.
Reject a replay outside source coverage or an invalid/reversed interval. Verify
that rejected events cannot enter the definitive reel and existing files are
protected from overwrite. Run short-clip full decode and relevant exporter tests.

Open decisions: default replay length and slowdown, whether non-goal plays replay
by default, and final presentation. These do not block the independent UP-001
experiment. No existing exporter is changed by this draft specification.
