# FE-002: view without perspective

Status: implemented as a bounded exercise, owner review pending, 2026-11-04. Authority: U27 in
`docs/SPECIFICATIONS.md`. Depends on the pose fitted in FE-001.

## Requested behavior

The owner reports the corrected view still looks deformed: goal verticals diagonal, near
players huge, far ones tiny. The owner asks whether perspective can be removed, as an
isometric view.

## Findings

- Diagonal posts come from tilting a rectilinear view, not from the lens. In a level view
  each post spans at most 0.4 degrees of longitude.
- A single camera gives correct perspective-free geometry only on the ground plane. Projecting
  the frame onto the ground stretches anything above it away from the camera.

## Implemented slice

`experiments/iso_view.py`, at most 30 s, CPU only. The empty pitch is the median frame on the
ground, drawn axonometrically (axes parallel, 38 degree elevation, one scale for heights).
Goals are drawn from the fitted model. Each foreground blob becomes an upright card at its feet,
sampled through the pose, with the feet taken as the blob's ground point nearest the camera.
Clips go to `outputs/zoom-<id>/` so the viewer lists them.

## Limits

No player or ball detection, tracking or identity. Touching players merge into one card, a
partly hidden player can lose its feet, and foot positions are unsmoothed, so they may jitter.
A ball in the air is drawn flat, at the wrong place. Far players keep their low source
resolution. Positions inherit the by-eye pose. Pitch appearance is a median, so lighting is
static.

## Acceptance

`experiments/test_iso_view.py`; frame count and full decode of the clip; owner review of the clip.
A later slice can add a detector through the Nexo queue, tracking and x2plus on each card.
