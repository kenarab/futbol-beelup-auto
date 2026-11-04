# HL-002: review candidates, match viewer and play zoom

Status: ready, 2026-11-03. Authority: U25 in `docs/SPECIFICATIONS.md`; event and score
contract inherited from HL-001. First match: 37434351 (2026-11-02), because the owner
reports about 17 goals (about 10-7), which gives a rough recall reference.

## Requested behavior

1. Semi-automatic candidates for high-impact moments, starting with audio on CPU.
2. A local page similar to Beelup's player: the match video, a timeline with candidate
   marks, the roster, and manual notes the owner adds next to the machine's notes.
3. A zoom exercise: zoom in on the zone of play, zoom out on long passes, and upscale
   after the zoom.

## Slices and limits

- **Candidates:** `experiments/audio_candidates.py` writes `status:
  unverified_candidates`. They stay candidates until the owner marks them. Output:
  `$FUTBOL_DATA_DIR/outputs/candidates-<id>/audio.json`.
- **Viewer:** `experiments/match_viewer.py`, standard library only, bound to 127.0.0.1
  by default. Owner notes live in `$FUTBOL_DATA_DIR/matches/<id>/notes.json`, separate
  from candidates. No source media is modified. Machine candidates and owner marks are
  displayed distinctly, and no score is derived from marks in this slice.
- **Zoom:** one interval of at most 30 s, CPU. A virtual camera over a Pannini view
  follows foreground motion with a fixed-camera background model. It is a motion
  heuristic: it does not detect the ball, and "long pass" means motion spreading across
  the pitch. Lanczos runs after the crop as the CPU reference.
- **x2plus after zoom:** GPU inference goes only through a new Nexo profile and is never
  invoked directly. The proposal waits for the owner to accept the camera behavior, so
  GPU time is not spent upscaling a path that will change.

## Acceptance and verification

- Report candidate counts, and after owner marks, how many reported goals were found
  and how many clips were reviewed. Numerical targets are agreed after that baseline.
- Each candidate and note maps to source seconds of the unchanged `match.mp4`.
- Viewer test: page, range request and note round trip against the running server.
- Zoom clip: frame count and decode check, plus camera path JSON mapping output frames
  to source PTS and crop. Visual quality awaits owner review.

Non-goals: automatic goals or score, identity, ball tracking, whole-match zoom, public
hosting. Prior HL-001 prerequisite of upscaling review is waived for this slice by the
owner's request to proceed; it does not validate version 2.
