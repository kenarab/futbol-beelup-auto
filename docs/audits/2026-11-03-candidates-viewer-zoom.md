# HL-002 first run on match 37434351 — 2026-11-03

Requirement: U25. Base revision: `4086325`, with uncommitted experiment files.

## Audio candidates

`experiments/audio_candidates.py` ran on CPU in about 5 s and wrote 40 unverified
candidates to `outputs/candidates-37434351/audio.json`. Precision and recall are unknown
until the owner marks them; the owner's reported about 10-7 is the rough goal reference.

## Viewer

`experiments/match_viewer.py` is bound to 127.0.0.1:8871. `experiments/test_match_viewer.py`
passed (6 tests). Live checks: page 200, video range 206, match API returned 40 candidates
and the roster. The browser UI itself has not been exercised by the agent or the owner.

## Zoom

`experiments/play_zoom.py`, source seconds 927-957 (about candidate 15:47), CPU only, about
55 s. `experiments/test_play_zoom.py` passed (3 tests). Outputs in `outputs/zoom-37434351/`:
`zoom-lanczos.mp4` and `wide-reference.mp4`, each 750 frames, 30.000 s, full decode exit 0;
`camera-path.json` maps output frames to source PTS and viewport. Viewport width ranged
630-1280 of 1280.

The first attempt was discarded: motion weighting favored near players and the grass-color
mask also covered trees and fence. It now uses a provisional pitch polygon and apparent-size
weights, both read from one 2026-11-02 frame. They are not calibrated for other matches.

Limits: motion heuristic without ball or player detection. Lanczos adds no detail. x2plus
was not run. Camera quality awaits owner review.
