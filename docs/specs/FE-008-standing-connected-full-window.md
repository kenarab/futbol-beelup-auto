# FE-008 — Connected standing illustrated players over the complete window

Date2026-11-23. Status: complete temporal diagnostic; anatomical/visual acceptance
failed. The900s view is not an accepted reconstructed match.

## Owner request and previous failure

Owner20:36ART accepts the visual direction, but requires joined bodies/four
connected limbs, no player image or cast shadow duplicated on the floor, a
standing-body assumption, and the complete20:15–20:30 window rather than another
four-second sample. Shadows may constrain contact/light/height; they are not
part of the body. FE-007 still reconstructed the mixed image as one surface.
Previous900s detections/movie are not900s of accepted reconstructed human bodies.

## Representation and limits

Separate a temporally estimated static photographic background from moving
person silhouettes. Use local instance segmentation plus17-keypoint human pose
to locate foot support and preserve connected limbs. Render image-derived,
illustrated silhouettes as connected thin extruded surfaces on a vertical plane
through the inferred contact point. These are standing visible-surface models,
not generic stick/cylinder avatars or recovered complete human anatomy. Preserve
the actual visible silhouette and appearance; confident pose can bridge small
mask gaps, not invent an occluded arm. Unknown anatomy/occlusion remains flagged.

Ground/world mapping reuses the existing approximate fisheye calibration.
Place each person once above that plane; no moving full-image floor texture.
Body and shadow masks are distinct. Static background is estimated across the
entire window and checked for residual people/shadows; no rectangular source
fallback that reintroduces a duplicate body on the floor. Ball/goal handling
must distinguish observations from assumptions; no ball-height claim.

Source is the already preserved1024-square appearance movie and22488-entry
native-PTS timeline covering900..1800s. Sample4500instants/5Hz with three corrected
views for segmentation/pose, retain original source-index/PTS mappings, and
animate from the original current RGB25fps movie with interpolated tracked
geometry. Geometry rate and missing tracks are explicit; do not call this
native25fps inferred3D or guarantee all ten tracks without validation.

## Execution contract

One new Nexo-reviewed CUDA job; no old profile reset or directCUDA. Existing
YOLOv8n-seg checkpoint plus small officialYOLOv8n-pose checkpoint; existing pinned
runtime/AGPL. Maximum3600s,oneattempt,4096MiBdeclaredVRAM,3072MiBallocator,
2.25GiBestimatedRAM with temporaryHigh3.25/Max4/Swap1 under coordinator review;
restore2/4/1 safely at final state. Memory remains measured, not guaranteed.
Outputs <=2GB, experiment-disk reserve10GiB; final viewer target<=1GB.
Buffered block writes every1–5s/close, telemetry and /proc/self/io preserved.

Rust CLI owns association, standing contact/plane projection, connected human
mask constraints and exported geometry; Python adapters own model/OpenCV/codec
calls, packaging and source-time validation. Browser only presents the exported
surface motion and image texture. No new agents or hosted viewer.

## Acceptance and verification

- Full900s temporal coverage and explicit source index/PTS mapping, including
  near-end seek; a short regression may debug the code but is not the delivery.
- Orbitable image-derived human surfaces with one connected body per observation;
  four limb chains retained when confidently observed. Report uncertain limbs,
  overlaps and missing players; never force10/5+5 to fabricate tracks.
- Foot-plane contact and positive standing extent checked; no triangle spans
  separate people, no body/cast-shadow duplicate in the photographic floor.
- Actual illustration retained and unknown backs labeled/limited in the view.
- CPU geometric tests cover ground contact, connectivity and depth separation;
  model preflight initializes noCUDA. Full run records runtime/RSS/VRAM/energy/
  bytes, status and full sample counts. No retry without revised concrete review.
- Browser tests exercise orbit and playback/seek at120/450/780/899s, model/movie
  synchronization, stable scene scale and bounded resident buffers. Inspect
  representative rendered frames against the source and shadow/background masks.
- Flat local bundle, pinned vendors, Nexo-authenticated delivery only. Every
  binary<=8MiB/max32chunks; any largeMP4 uses existing per-file reviewed opt-in.

## Evidence sources and decisions

Official Ultralytics pose documentation (retrieved2026-11-23) describes COCO17
human keypoints; this does not establish fisheye accuracy. Use corrected views.
https://docs.ultralytics.com/tasks/pose and /models/yolov8.
Liu etal., CVPR2023, "What You Can Reconstruct From a Shadow" studies3D recovery
from shadows with a light/ground image-formation model. This supports retaining
shadow constraints, not treating unknown stadium lights as calibrated views.
https://openaccess.thecvf.com/content/CVPR2023/papers/Liu_What_You_Can_Reconstruct_From_a_Shadow_CVPR_2023_paper.pdf

Local decision: begin with ground/standing contact from observed ankles and
silhouette, retain shadows as separate diagnostics. Do not fit arbitrary light
origins or claim recovered limb depth from a single uncalibrated shadow. A
multi-light consistency fit may refine support later if residuals justify it.

## Independent review and corrective continuation21:06ART

Owner explicitly requested a reconstruction/scanning critic. The independent
read-only reviewer rejected v1: raw sample2250 has1segmentation+9poses; camera
framing cuts distant heads; only262/4500samples have10figures. Source25fps RGB
combined with held5Hz masks can ghost. Connectivity alone is not human anatomy;
the6cm extrusion remains2.5D, not recovered body volume. Do not publish v1 as a
satisfactory reconstruction or silently reuse its quality claim.

V2 changes: six views [(0,-40),(-60,-22),(60,-22),(0,0),(-40,+25),(40,+25)]
chosen by CPU sampling of body support/head/torso across the calibrated court.
Positive pitch looks farther; old informal names had the sign reversed.
Retain source-partial bodies as partial. Use small officialYOLOv8s-seg and
YOLOv8s-pose instead of nano, both tasks/weights/hashes explicit, resolution1280.
All six matrices are leveled to world up, preserving forward direction. The
CPUproblem-frame probe uses these exact matrices and reports raw observations,
not unique players or validated anatomy. New profile/oneattempt,
same3600s/4096MiB/2.25GiBdeclaredRAM/temporaryHigh3.25/restoration, not a v1reset.
RAM estimate includes v1measured1.815GiB plus larger weights and view maps.

Texture is encoded from the identical4500sample indices at5fps. Hold UV/mask
with its own image; interpolate only surface positions. This removes that
particular time mismatch but does not establish correct anatomy or25Hz pose.
Enforce one-to-one pose↔mask matching and flag/split multiple confident torso
seeds within a mask. Preserve photographic background without toon processing.
Review real captures and source overlays before any new publication. Complete
900s temporal processing does not prove ten accurate people in every sample.

## Final diagnostic review22:35ART

V2completed4500samples/54000model calls in956.3996sworker, with938MiB sampled
processVRAM and1.8379GiBsampledRSS. Nexo restored2/4/1kernel limits and preserved
the receipt; no new CUDA remains active. Rust geometry took31.9337s. Full viewer
is424382542bytes, including both original reference and exact5Hz keyframe
appearance. Public geometry uses30chunks plus one static-background binary,
each<8MiB; at most two geometry chunks resident. Shadow/light calibration,
metric anatomy and10stableplayers remain unvalidated.

Reviewer rejects anatomical quality:3..17surfaces,889/3600post-reported-kickoff
samples with exactly10,5308track fragments. These counts measure detections,
not accuracy or player identities. Functional checks passed900s seeking and
playback, camera independence and static nonvideo floor. Reviewer inspected
210/450/780/899s and side captures; missing/deformed bodies persist. Publish
only the explicitly labeled diagnostic, preserving the full window instead of
misrepresenting a short clip. FE-009 separately explores a real anatomical rig.
No acceptance follows from four-connected masks or6cm extrusion.
