# HL-004: owner marks as training data

Status: in progress, 2026-12-10. Authority: owner request 2026-12-10, "Me gustaría
que lo que haga yo a mano sirva para entrenar modelo", together with resuming match
upscaling and summaries (HL-001, HL-003). Builds on the viewer notes of HL-002.

## Problem

Notes alone are not a training set. A goal mark says where a goal is, but an
unmarked moment says nothing unless the owner watched it. Marks made only on machine
proposals are biased toward what the proposer already finds.

## Behavior

1. **Continuous review span** (viewer). `T` or the button opens a span at the current
   time; `T` again closes it. Stored as a note `kind: tramo` with `end_seconds`.
   Owner contract inside a closed span: every goal (`gol_blanco`, `gol_negro`, `gol`)
   and every save (`atajada`) is marked. `jugada` and `nota` stay non-exhaustive.
   Playback speed is free; the mark time is `video.currentTime` at the keypress.
   Outside a proposal review, a decision more than 8 s from the last mark creates a
   new note; before, a second `B` silently edited the previous goal.
2. **Dataset export** (`experiments/label_dataset.py`, CPU). For each archived match
   with notes, writes one JSONL row per labelled event or span to
   `$FUTBOL_DATA_DIR/outputs/labels/labels-<date>.jsonl` and a manifest with match,
   source SHA-256 from `preservation.json` when present, camera/venue and counts.
   Labels refer to source seconds of `match.mp4`, so any later model (signal or
   video) reuses them without relabelling.
3. **Window labels.** On a 0.5 s grid: positive for a kind within ±3 s of a mark of
   that kind; negative inside a closed span farther than 10 s from any such mark;
   ignored otherwise. `nada` on a proposal adds a negative window at that proposal
   (source `proposal_review`, flagged as biased).
4. **Baseline training** (`experiments/train_events.py`, CPU, NumPy). Features are
   per-hop audio shout-band energy context (±10 s), available for every camera;
   camera-specific motion joins later. Logistic model, evaluated leave-one-match-out.
   Reports recall and precision of peak-picked detections (25 s spacing) against an
   audio-only z-score baseline on the same held-out match.

## Limits

- Below the minimum (2 matches with closed spans, 20 review minutes, 10 goal marks
  in total) training writes `status: insufficient_labels` and no metrics.
- Signal features are weak; the point of this slice is a reusable, unbiased label
  set. A video model (GPU, through Nexo) is a later slice using the same labels.
- Marks are owner judgements at keypress time, not frame-exact events.
- Local only; no artifact, CDN or portal. No GPU, model download or agent.

## Acceptance

- Unit tests: span validation (end after start, closing an open span), window
  labelling (positives, negatives, ignored band, proposal negatives), minimum
  threshold, leave-one-match-out split never trains on the held-out match.
- Export on the real data root runs and reports counts, even if zero.
- Viewer: server tests for `tramo`; browser behavior pending owner use.

## First run, 2026-12-10

Real data root: 0 owner notes, so export wrote empty labels and training reported
`insufficient_labels` (outputs/labels/*-20261210-155422.*). Audio features for
38441618: 9609 hops, 8.6 s, 0.93 GB peak RSS, cached under
outputs/features-38441618/. Tests: test_label_dataset 6/6 (synthetic matches: held-out
never in training, recall >= 0.75), test_match_viewer 10/10, viewer JS parses.
Browser behavior of review spans pending owner use.
