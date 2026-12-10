# FE-001: fisheye correction from a library camera model

Status: implemented with approximate measures and painted marks, Lean proofs compiled; surveyed calibration
pending, 2026-11-04. Authority: U26 in `docs/SPECIFICATIONS.md`.

## Requested behavior

The viewer shows the corrected image by default. The correction uses an established camera
model instead of the earlier provisional one. Lean proves what can be proved of the method.

## Model

World point `X`, camera pose `R, c`, then the OpenCV fisheye (Kannala-Brandt) model:

```text
camera = R (X - c)                         perspective: pose only
theta  = angle between camera and the optical axis
r      = f (theta + k1 theta^3 + k2 theta^5 + ...)
pixel  = center + r * unit(camera.xy)      fisheye: lens only
```

A pose sends a 3D line to a 3D line, so line straightness constrains the lens regardless of
camera position. Lines do not fix pose, and barely fix the angular scale: nearby `f, k`
leave lines equally straight. That is why measured dimensions matter.

## Implemented slice

- `experiments/fisheye_calibrate.py` minimizes each ray's distance to its line's plane,
  through `cv2.fisheye.undistortPoints`. It selects the variant with the smallest worst
  leave-one-line-out residual. Output: `experiments/configs/lens-cancha3.json`.
- Viewer: WebGL virtual camera over the unchanged video, rectilinear by default, with
  Pannini and original options. Lens values are read from that config.
- `lean/FisheyeProofs.lean`: pose keeps lines, rectilinear keeps them straight, the radial
  model inverts where its derivative is positive, Pannini bends a line into a parabola.

## Known limits of the fit

Points are unweighted, so the near sideline with 256 of 620 points dominates. Other lines are
short or lower contrast, and their residuals are near pixel noise. The far grass edge is
not a painted line, and the end-line seeds have a kink at the top. The lens is fitted on one
match and assumed for all of Cancha 3 until checked.

## Next slice: metric calibration

Input: owner's measurements of Cancha 3: goals, pitch, camera position; lens model if the
venue knows it. Minimize pixel reprojection error over `f, k, center, R, c` for surveyed
points, weighting lines equally, then validate on points left out. Starting points:
`cv2.fisheye.calibrate` and `cv2.fisheye.solvePnP`. Compare with other libraries, recording
their exact model and revision, only if they change the held-out error.

## Acceptance

- Held-out residual reported per line against the previous lens (`f=363`, center 512).
- Near sideline deviation in rectilinear and Pannini output.
- Owner confirms in a real browser that lines look straight.
- Lean file compiles against Mathlib with no `sorry`. Proofs establish the mathematics, not this lens.
