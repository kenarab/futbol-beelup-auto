# CPU fisheye review and one-line optical hypothesis

Authority U13/U14; specification precedes the bounded CPU experiments. Input:
35379808, 2026-09-14, nominal 20:20, combined-media 900.48 seconds; source SHA-256
294f0c996c916818c66a33a931960ab169a029d6b4d7d726fee57be6190cc27d.
No upscaler/detector/GPU inference ran in this review.

First inspected original/rejected cylindrical geometry and six rectilinear
variants using the assumed 180-degree equidistant input: horizontal FOV 110/140
with roll 0/−15/+15, then 110/120 with roll +15. Wide edges visibly stretched;
narrow views omitted goals. These are rejected/unaccepted previews, not a new
calibration. Their static gallery and exact filters are preserved under
<data>/outputs/fisheye-review-20261025-35379808/geometry.json.

## Measured follow-up

Selected 46 points along the near painted sideline from source x 40..940, step 20.
Manual vertical seeds restrict each brightness search to ±11 pixels; the selected
points were overlaid and visually checked on that actual painted line. Saved
manual seeds, selected coordinates and overlay provide association evidence.
They are assumptions/tuning data, not independent validation labels.

With fixed image center 512,512 and an equidistant lens hypothesis, unproject each
pixel radius r to angle r/f, then form unit rays. Rays to a straight 3D line lie
in a plane through the camera. Search f 220..550 pixels at 0.5 pixel steps, minimizing
the smallest/second-smallest singular-value ratio of the ray matrix.
Best f 363 pixels, effective input FOV 161.6277637 degrees; fitted-line residual
0.007610905 versus 0.038416950 for the old 180-degree assumption. This reduction
applies only to the fitted line. It does not establish physical lens FOV, correct
principal point, independent-line accuracy or a calibrated camera.

experiments/fisheye_line_fit.py reproduces the result from selected_points in
the external fit.json. Two offline tests passed: known 363-pixel focal length
recovered from two synthetic straight-line geometries, and invalid/degenerate
input rejected. Command: .venv/bin/python -B -m unittest discover -s experiments
-p test_fisheye_line_fit.py -v. Recomputed actual-point fit matched the original
measurement. No package/model download or full application retest was needed.

One initial fitted viewport used 130-degree output FOV and clipped goal edges.
The fixed-lens review pair uses wide 138 degrees and local 90 degrees, aspect-
consistent vertical FOV, yaw 0, pitch 25, roll 15, 1280×720, v360 Lanczos interpolation.
The wide inspected frame contains the goals with peripheral stretching/black
regions; the local view has less context and a fixed manual direction. Neither
is automatic ball following or accepted geometry. Other lines, viewpoints and
moments need review before this lens hypothesis is used for video/GPU work.

Artifacts: <data>/outputs/fisheye-line-fit-20261025-35379808/ holds source.png,
fit-points.png,fit.json,geometry.json,corrected.png,wide-review.png,local-review.png,
view-pair.json and static pages comparison.html/views.html. Existing handed-off
gallery files were not modified. Media hash registration lists and recomputed
fit remain under ~/home.codex/tmp/fisheye-review-20261025/plumb-line/.
Nexo received the registration requests; owner visual approval and publication
verification remain separate from the numerical fitting result.
