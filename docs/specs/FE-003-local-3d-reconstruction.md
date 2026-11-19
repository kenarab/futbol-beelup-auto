# FE-003: local 3D reconstruction from the football footage

Status: specified for Claude, 2026-11-19. Coordinator: @agente_coordinador.
Current delivery is this specification, researched source inventory and handoff;
no model installation/download, inference, training, service or agent launch.
Review: proportional coordinator review of geometry, licenses and resource bounds;
no independent reviewer was launched. Hardware/runtime feasibility remains untested.

## Owner request and refinement

The owner says the corrected fisheye images look3D and wants to explore local
reconstruction models using the original or corrected footage. They clarify that
the camera stays in one place, but the wide-angle perspective changes as a player
moves; parts of an object can be seen from different angles. Preserve that idea:
look for useful observations of a moving/turning player, not only a static scene.

Distinguish three sources of change:

1. Reprojecting one fisheye frame changes the image plane/view direction while
   retaining the optical center. It changes appearance but adds no physical
   baseline or newly observed surface hidden in that original frame.
2. A player translating or turning changes the camera-to-body direction and can
   reveal different surfaces over time, even with a fixed camera. This is useful
   object-relative evidence, conditional on association and the motion model.
3. Human articulation also changes shape/pose. Treating these frames as views of
   one rigid stationary scene mixes body motion, occlusion and geometry.

These are local geometric deductions, not claims of measured reconstruction.
The current FE-002 ground plane with upright image cards is a visual baseline,
not recovered body volume. Single-view learned geometry includes model priors;
unknown backs/occluded surfaces remain inferred even if a render looks convincing.

## Questions and chosen first slice

Can a small local model produce useful depth/point geometry for this scene,
which input projection behaves best, and does the geometry remain coherent over
a short interval? Separately, does one moving/turning player provide sufficiently
clear observations to justify a later body-mesh experiment?

Start with MoGe2 Small as a direct geometry baseline; compare DA3 Small in a
second bounded profile. These are candidates, not installed/validated engines.
Do not begin with full-match processing, NeRF/3DGS training or multiple large models.
The fixed scene has no camera-translation baseline; classic SfM alone will not
obtain new triangulation evidence just from our virtual pans. Object-centric
reconstruction needs explicit motion/rigidity/body priors rather than pretending
the background camera moved. No metric3D accuracy is promised.

## Researched local candidates

Official source snapshots, code/license hashes, exact model revisions and weight
LFS SHA256 values: [source inventory](../research/3d-sources-2026-11-19.json).
Sizes below are published file bytes from metadata, not downloads or VRAM needs.

| Candidate | Intended use | Code / selected weights | Observed weight file | Decision |
| --- | --- | --- | ---: | --- |
| MoGe2, Ruicheng/moge-2-vits-normal | Single-image points/depth/normals, FOV conditioning | MIT; inherited DINOv2 Apache2.0 component | 140550416B, about0.141GB | First geometry pilot |
| depth-anything/DA3-SMALL | Relative depth, pose and pose-conditioned geometry | Apache2.0 | 137248940B, about0.137GB | Second comparator; no metric-scale or Gaussian-head assumption |
| SHARP | Single-image Gaussian representation and nearby-view rendering | Code and weights have separate Apple terms; model is research-only | Not inventoried | Later rendering candidate, not first geometry test |
| VGGT | Joint geometry from images | Code/custom license; original weights noncommercial, separate commercial checkpoint gated | Not inventoried | Deferred; no useful camera baseline can be manufactured by reprojection |
| SAM3D Body | Single-image human mesh, optionally guided by masks/keypoints | SAM License; checkpoint access required | Not inventoried | Body follow-up after observing an adequate player crop |

Do not call all candidates unrestricted open source. Code and checkpoint licenses
are distinct. Checkpoint access, local compatibility and derivative dependencies
must be checked before future use; this spec does not accept gated terms or
upload footage. The two small weight files total277799356B (about0.278GB), excluding
runtime/dependencies, caches and outputs. No guarantee that every candidate fits
our RTX3060/12GiB or Nexo's shared reservation.

Code pins: MoGe2 candidate925b8ed835a7a9cdb7578ba15c658a0afc969030
(predates MoGe3); DA3 3d835ec1a5802d64a8b8b15f817a1ab54809bfe4.
MoGe's newer main defaults to MoGe3 and a different dependency/CUDA stack: do
not install main/all extras or reuse its default model blindly. Verify the
candidate revision's v2 API against its pinned checkpoint and isolate the runtime.
Do not mutate the existing x2plus environment. DA3 Small does not have the Gaussian
head listed for larger variants; no gsplat extension is needed for this pilot.

## Input and projection contract

Use complete match37434351 first, because FE-001/FE-002 geometry evidence belongs
to it. Select one4second interval within source927–957s, with8 frames at2Hz.
A CPU contact sheet of at most30 frames can select a visibly moving/turning,
adequately visible player; freeze exact actual PTS and selection rationale before
GPU submission. If no suitable turn is visible, say the temporal/body question
was not exercised. Do not silently expand the source or inference window.

Pin original SHA256, input revision, actual decoded PTS, camera/lens config hash,
pose and provisional physical dimensions. The dirty working lens config is not
an immutable source: resolve its owner-preserving integration separately before
pinning an admissible clean worker HEAD. Do not commit unrelated edits for admission.

Eight matching times, three representations,24 inputs per model:

- Original circular fisheye, including valid-circle mask: an out-of-distribution
  diagnostic control for a perspective-trained model. A rectilinear K predicted
  from it is not a validated fisheye calibration; its point map is not accepted
  as metric scene geometry. Compare appearance/depth ordering on shared visible
  rays, keeping this limitation explicit.
- Direct original-to-rectilinear central view, initially70degree horizontal FOV:
  recommended geometry input. Preserve its exact K, view rotation, crop/resize
  pixel-center conventions and source-to-view map. Use the known view FOV where
  the selected API supports it; record any model intrinsics used/overridden.
- Existing Pannini view of the same central angular region: diagnostic input for
  whether the preferred display helps or harms the model. Pannini is not a
  pinhole image; do not attach one arbitrary K and declare a valid point cloud.
  Valid3D requires an adapter with calibrated rays and the model's documented
  depth convention; otherwise label it diagnostic-only. Reprojection to a valid
  rectilinear view remains possible but adds no observations.

Keep inference resolution bounded: longest side at most518 pixels, aspect ratio
preserved, official required padding/resize recorded and mapped back. Respect
model-specific resolution controls; do not stretch images to fake equal views.
Evaluate only intersecting angular support when comparing inputs with different
canvas/FOV. Exclude black borders, unsupported rays and singularities. No x2plus
before geometry in the first pilot: generated texture must not become evidence.

Depth is not automatically distance along a ray. Record whether output is camera
z, radial distance or relative depth/point coordinates. Raw fisheye/Pannini
controls cannot be backprojected as if they were corrected pinhole inputs.
For valid perspective data, test geometry round trips and view-to-source mapping;
mask ill-conditioned rays instead of clipping them into plausible positions.

## Temporal player experiment and controls

Manually associate one anonymous player across the8 source times and mark its
visible mask/keypoints where practical. Do not infer a nickname from shirt color.
Record image scale, occlusions, turn visibility and which surfaces are actually
observed. Show the raw and corrected crops side by side: distortion-only apparent
shape change must be distinguishable from real translation/rotation/articulation.
Do not merge independent per-frame body poses into one stationary volume.

First pilot uses scene models and these observations, not a full4D body pipeline.
A later SAM3D Body slice can fit per-frame meshes with one shared shape and varying
pose/world transform, retaining occlusion uncertainty and tracking gaps. Its
upstream single-frame model is not a ready-made validated temporal tracker.
That slice needs its own checkpoint/rig license, resource inventory and profile;
no automatic installation of detectors, extra FOV models or gated body assets.

For the static scene, mask moving people before judging temporal depth stability.
Ground/goal analytical geometry and FE-002 cards are non-neural comparison views,
with approximate dimensions labeled. Multiple virtual views from one frame must
have the same camera center/zero translation in any metadata sent to a model.
Model-predicted camera movement in this setup is an error to inspect, not a newly
measured camera path. Original moving bodies do not make the static scene multi-view.

## Proposed execution bounds for later implementation

Current request authorizes SPEC/handoff only. Proposed pilot controls for Claude
when implementation/execution is requested:

- One model/worker at a time; MoGe2 first, DA3 second. Separate new reviewed Nexo
  profiles, one attempt each, at most24 inputs/model (48total). No auto-retry,
  fallback, checkpoint substitution, training or whole-match pass.
- Each profile maximum290s plus10s termination grace; internal deadline280s.
  Aggregate maximum600s including both termination allowances; queue wait separate.
- Initial admission estimates per worker: RAM2GiB, VRAM4096MiB, scratch1GiB,
  outputs0.5GiB. These are unmeasured proposals, not approved Nexo allocations.
  Reconcile actual package/model peak and current policy before registration;
  resource rejection is evidence, not permission to raise quotas.
- Fetch explicit pinned checkpoint files only, verify expected bytes/LFS SHA256,
  record actual license and environment lock. Resolve dependencies before launch,
  estimate disk for the environment separately (cap3GiB proposal), no blind all
  extras or remote inference. Inference must run offline from local files.
- Follow current experiment-disk and10GiB reserve rules for disposable outputs;
  TMP/cache/staging stay under ~/home.codex/tmp. Durable source media and model
  archives stay under configured external storage. Record every explicit path.
- Apply escritura-disco: one buffered manifest/array block per worker or interval,
  checkpoint completed blocks, flush every1–5s and close, no per-frame fsync/files.
  Measure /proc/<pid>/io write_bytes/syscw and file count. Keep only selected
  stills/meshes plus compressed numeric blocks; no thousands of PNG/PLY files.
- SIGTERM/deadline/OOM must stop the model and encoder children, preserve explicit
  partial/failure state and prevent an unfinished result from appearing complete.

## Minimal integration boundary

Futbol owns footage, calibration, geometry semantics and scientific acceptance;
Nexo owns admission/publication transport. No new shared service or generic3D
platform. Current arquitectura-software policy requires a Rust engine with CLI:
plan/manifest/process control/export validation belong there; call pinned upstream
Python inference as an external worker where needed, without rewriting neural
models or duplicating geometry in the web UI. Reuse existing camera code through
an explicit boundary; do not rewrite the legacy application during this experiment.
Command names/interfaces must be specified before implementation; none are claimed
to exist today. No backend daemon, Gradio public link or browser upload.

## Evidence, comparison and acceptance

Deliver one report grouped under Fútbol when publication is later requested:
original/corrected/Pannini controls, depth/normal maps, colored3D points or mesh,
small bounded camera-motion preview and selected anonymous-player observations.
Label observed surfaces, model priors and missing data; a novel-view hole remains
unknown, not a recovered back surface. PLY/GLB are offline artifacts unless Nexo's
allowlist supports them; use approved HTML/PNG/MP4 previews without widening it.

Record and validate:

1. Source hashes/actual PTS, all mappings, projection/depth convention, input mask,
   model/code/config revision, weight size/hash/license and complete local runtime.
2. Finite values and valid-pixel fraction, scene-coordinate/scale convention,
   source reprojection error on valid inputs, ground-plane residual and goal-post
   orientation. A low self-reprojection error alone does not prove correct depth.
3. Static-region temporal drift with one alignment fitted on the first frame and
   frozen, not a new scale fit each frame that hides flicker. Keep moving-player
   motion separate. For DA3, do not treat relative scale as measured meters.
4. If a scale/alignment uses chosen ground samples, report different held-out
   samples; these validate consistency with provisional geometry, not surveyed
   accuracy. No PSNR/SSIM claim on unseen views without real corresponding images.
5. Runtime split (load, geometry, model, transfer, export), allocator peaks and
   main-process versus whole-scope memory distinction; queue wait and disk IO.
6. Owner review of depth, silhouette/occlusion and temporal rendering. Report
   unsupported player surfaces, merged players or a model that fails on fisheye.
   Inconclusive/failed is an acceptable bounded scientific result, not a reason
   to scale the campaign or replace the model silently.

Before GPU: meaningful CPU regression fixtures for synthetic fisheye/rectilinear
ray round trips, non-pinhole rejection, exact PTS selection, same-center metadata,
mask/scale alignment and interrupted block publication. After GPU: expected24
case records/model or explicit partial state, finite/mask checks, export decode,
hashes and report links. Concrete test/CLI commands and acceptance masks must be
added with the implementation; no claim that these tests or models ran today.

## Sources and decisions

Source mappings: docs/SPECIFICATIONS.md section Local3D reconstruction, and the
linked inventory. Official references retrieved19 November2026: MoGe repository
and selected model metadata; DA3 README/model card; SHARP README/model license;
VGGT README/license; SAM3D Body README/install/license; COLMAP camera models.
Local design decisions are the input comparison, static/body separation, sample
and budget bounds, Rust/upstream-worker boundary and acceptance checks above.
Fixed-camera observability and player-motion reasoning are geometric deductions,
not measured model performance. Compatibility with our footage/GPU remains unverified.
