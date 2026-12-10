# FE-001 line-based lens fit — 2026-11-04

Requirement: U26. Input: median of 120 frames of match 37434351, 900-4000 s. Base revision
`4086325`, with uncommitted experiment files. Evidence:
`outputs/fisheye-calibration-37434351/` (`fit.json`, `median.png`, `lines.png`).

## Metadata search

`ffprobe` tags, file strings and Beelup's playlist JSON give no camera, lens or capture
parameters. Available: encoder `Lavf58.45.100` (re-encoded), 1024x1024, about 25 fps, about
1 Mbps, label `racketdf03.cam.35`. The playlist's `hay_eventos` is true, but 0 of 2416
segments are marked `es_evento` on 37434351 and on 37078942.

## Worst leave-one-line-out residual, five long lines, degrees

| Variant | Worst |
| --- | ---: |
| center from image circle, `f` only (selected) | 0.253 |
| all free (`cx, cy, f, k1, k2`) | 0.491 |
| center from image circle, `f, k1` | 0.508 |
| center from image circle, `f, k1, k2` | 3.029 |

Selected: `cx 514.69, cy 508.16, f 369.02`, `k1 = k2 = 0`. Per-line selected holdout: near
sideline 0.253, left box 0.047, right box 0.093, right end line 0.194, far edge 0.193.
Previous `f=363`, center 512, measured on the same lines without refitting: 0.250, 0.050,
0.097, 0.199, 0.230. The new lens is therefore not measurably better on these lines; it
adds a center estimated from the image circle and a model ready for measured data. Without
the far edge, the all-free fit diverged to `f` about 2066, showing weak identifiability.

## Output straightness

Largest deviation of the near sideline from a straight line, percent of its length:
rectilinear 1.07, Pannini 13.30.

## Verification

Unit tests pass: `experiments/test_fisheye_calibrate.py`, `test_match_viewer.py`,
`test_play_zoom.py`. `node --check` passed on the viewer script. A Python port of the shader
formula on the median frame shows straight painted lines in the rectilinear view; the first
port had a tilt sign error, which did not exist in the page's script.

Not verified: the shader compiled and rendered in a browser (two headless Chromium attempts
gave no screenshot). Fetching a new Mathlib was denied as external code; see Lean check.
Lens validity on other matches not checked.

Sources: [Kannala and Brandt model paper](https://www.researchgate.net/publication/6899685_A_generic_camera_model_and_calibration_method_for_conventional_wide-angle_and_fish-eye_lenses),
retrieved 2026-11-04 by search listing only. The OpenCV docs page returned HTTP 403; the API
was checked in the installed cv2 4.14.0, not against the published text.

## Lean check

Compiled `lean/FisheyeProofs.lean` with Lean 4.35.0 against the existing Mathlib v4.35.0
build in `matute-research/lean/Matute`, read-only through `LEAN_PATH`, without downloading
or changing that project. Nine theorems, no `sorry`; `#print axioms` lists only `propext`,
`Classical.choice` and `Quot.sound`. `lake build` in `lean/` was not run, since it would
fetch its own Mathlib. The proofs cover the model's mathematics, not this lens.

## Joint lens and pose fit with approximate measures

`experiments/fisheye_metric_fit.py` fits `f, k1`, rotation, camera position, pitch size and goal
offset in pixels, imposing only the goal size. Inputs are the owner's by-eye values in
`experiments/configs/cancha3-measures.json`. No unit test yet. All four starts reached cost
530.6. With a 2.5x2 m goal: `f 438, k1 -0.09`, camera at 4.58 m, pitch 28.2x13.6 m, axis 61.3
degrees below the horizon, azimuth 9.1 degrees. Corner errors are 5.5-9.9 px; held-out post
errors are 7.6-20.6 px, so this lens was not adopted and the viewer config is unchanged.

Forcing the camera to 2 m: cost 1056.6, same corner RMS 5.5 px, axis 61.8 degrees, so the tilt
is stable and the extra cost comes from line terms. Other goal sizes: 3x2 RMS 3.8 (camera
5.12 m), 2.5x1.7 RMS 4.0 (4.29 m), 3x1.8 RMS 3.1 (4.95 m), 3.66x2 RMS 2.8 (5.89 m, pitch
37.4x17.7). Height and goal size stay confounded until measured. Along the pitch, the camera is
at 52% from the left goal in this fit and about 47% from near-post longitudes of the line fit,
so the side is within the error.

Owner's later estimates, by eye: camera about 4 m high and about 60% of the pitch to its left.
Fixing 4 m with free position: cost 552.3, camera 52%, pitch 27.9x13.2 m, so the height agrees
with the free fit's 4.58 m, which the fit had reached without that value. Fixing 4 m and 60%:
cost 1540.8, pitch 31.0x14.6 m, heading 2.6 degrees. Free fit is 531; fixing 40% with free height
gives 2330. The owner says the camera aims left, while the fits head right; this stays open.

## Fit with painted marks, adopted lens

The owner confirmed the three marks are the center spot and penalty marks. They now enter the
fit: center at mid-length, penalties mirrored, all on the goals' axis, penalty distance free.
The 60/40 estimate is not used. `experiments/test_fisheye_metric_fit.py` passes. Output:
`metric-fit-marks.json`; the previous lens is saved as `lens-lines-only-backup.json`.

| Variant | Cost | Held-out posts, worst/mean px | Held-out marks px | Camera, pitch, penalty |
| --- | ---: | --- | --- | --- |
| goal 2.5x2, height free | 561.9 | 17.5 / 11.9 | 2.8, 11.0, 2.7 | 50%, 4.73 m, 28.2x13.6, 4.71 |
| goal 2.5x2, height 4 m (adopted) | 624.1 | 13.8 / 10.6 | 3.1, 15.0, 2.9 | 51%, 27.3x13.6, 4.62 |
| goal free, height 4 m | 210.1 | 12.7 / 8.9 | 3.1, 12.3, 3.5 | 51%, 23.8x11.6, goal 2.34x1.25 |

Adoption rule: worst and mean held-out post error below the earlier 20.6 / 13.4. The free goal
was excluded despite lower error, as a 1.25 m goal height is implausible. Adopted lens: `f 421.83,
k1 -0.0778`, center from the image circle. Rectilinear deviation: near sideline 1.17%, left box
1.42%, right box 2.57%, end line 2.03%, far edge 0.98%; Pannini near sideline 10.97%. The near
sideline's line residual rose from 0.253 to 0.387 degrees, accepted for a consistent pose. The
held-out center mark stays at 11-15 px, unexplained. Goal size and height remain by eye.
Lens validity on other matches is not checked.

## View without perspective

With the adopted pose, each post spans at most 0.4 degrees of longitude from top to base (level
view). Projecting a frame onto the ground gives a rectangular pitch and rectangular boxes, an
independent visual check of the pose, but stretches bodies. `experiments/iso_view.py` on source
927-957 s of 37434351: `outputs/zoom-37434351/isometrica-1547.mp4`, 1154x476, 750 frames, 30.000 s,
full decode exit 0, 3:34 on CPU. Cards per frame: median 10, min 4, max 17, so some frames merge
or lose players, or add spurious cards. `experiments/test_iso_view.py` passed (4 tests).
