# Independent reconstruction/scanning review — v1 rejected

Authority: owner23:57UTC/20:57ART requests a specialist to criticize persistent
ghosts, rather than making the owner discover them.
Reviewer role: `.agents/roles/reconstruction-3d-review.md`; inherited available
reviewer, exact model not exposed/verifiable. Read-only code/metrics/captures
review, no further agents, inference or artifact edits. Coordinator preserves
this summary of the review returned21:08ART. Owner visual acceptance is separate.

## Blocking evidence

- `standing-450.png` contains a composite cutout with incompatible head/torso/
  arm patches; raw sample2250 has1segmentation and9pose detections. Kind1without
  segmentation must remain an explicitly unlocalized surface observation, not
  silently become a fabricated model or disappear from coverage accounting.
- Held5Hz mask/UV sampling current25Hz RGB creates ghost pixels as limbs move.
  Use the identical selected RGB instant; do not interpolate its UV into a
  different-time photograph. Position interpolation remains a stated prior.
- Current virtual views clip distant heads: approximate ground-calibrated
  head1.7m at far-edge center projects y=-86 in the central view. Pitch sign:
  positive looks farther, negative nearer. Existing labels had inverted it.
- Component connectivity alone does not prove anatomy. Largest-component
  selection can discard limbs or retain merged people. Match pose↔segmentation
  exclusively; detect multiple confident torsos, separate/flag ambiguity.
- v1 counts0..16;262/4500samples exact10,214/3600postreportedkickoff (~5.9%).
  Track fragments5799. These are not reliable identities or verified motion.
- Six-centimeter extrusion is an assumed thin2.5D surface. A rotated cutout is
  not recovered complete human volume. Do not present it as a resolved scan.

The reviewer initially suspected a duplicated goal in a lateral capture, then
withdrew that claim: projected calibration corners agree with the source and
the apparent extra outline may be paint/stylization. Duplication is unproven.

Evidence snapshots: home.codex/tmp/football-standing-20261123/chrome-02/
standing-{210,450,780,899}.png and standing-side.png. Functional browser checks
passed navigation/playback/900s seeks and verified the floor uses a staticphoto,
but that does not pass the visual/anatomical criteria. V1 has not been published.

## CPU framing correction

Reproduced by `experiments/check_standing_coverage.py` against the existing scene
calibration. Source circle has2pixel margin; views1024x768/FOV80/16pixel margin.
6726positions sampled on0.25m grid, pitch±0.5m margin; seven points per upright
body: feet0/head1.9/torso.95 and torso±.4m inXY. Six views cover6480/6480source-
complete positions;246are already partial in original image. Result retained
in2026-11-23-standing-coverage-v2.json. This is sampled/calibration-dependent,
not a guarantee over every limb or arbitrary unseen body.

Views(yaw,pitch): (0,-40),(-60,-22),(60,-22),(0,0),(-40,25),(40,25).
Prefer unclipped observations; highest confidence alone can select a truncated
body even when a complete alternative view exists. V2 must recheck the failed
instants, not only an easy example. No automatic passing from10count alone.

## Later alternatives, not installed or promised

VideoPose3D official INFERENCE.md:
https://github.com/facebookresearch/VideoPose3D/blob/main/INFERENCE.md
maps2D COCO joints to a temporal3D skeleton without requiringSMPL. Its demo
selects one person; stable multi-person tracks and local6GB measurement remain
necessary. It is not itself the requested rendered human surface;CC-BY-NC4.0.

PIFu original official repository: https://github.com/shunsukesaito/PIFu
generates textured human surfaces withoutSMPL in inference. Its training/view
assumptions differ from this elevated sports camera. Runtime compatibility and
6GBVRAM remain unmeasured; codeMIT/checkpoint conditions must be retained.

Coordinator decision: reject v1 for delivery. Keep its observations and cost,
correct coverage/timing/person separation, then request the same reviewer to
inspect v2 captures before describing quality as improved. No old attempt reset.
