# FE-009 — Anatomical articulated body-volume pilot

Date2026-11-23. Status: bounded volume/motion pilot implemented and reviewed;
posture/motion quality failed. No900s articulated-body delivery. No new CUDA
authorized by this document alone. Continues the owner's request for connected human
bodies/four limbs, standing contact and genuine camera rotation, with a critic.

FE-008 silhouettes remain2.5D. Independent review rejects claiming recovered
anatomy from connectivity or a uniform6cm extrusion. PIFu original official
net_G endpoint returned HTTP404 from host; PIFuHD officially recommends>=8GB
VRAM, outside the owner's6GB allowance without an explicitly measured variant.
Do not silently replace either by an unverified checkpoint.

## Concrete model and scope

MHR (Momentum Human Rig), official facebookresearch/MHR v1.2.0, release target
ff84eb4e163acf08dee733da475a43c3254a9233, supplies a skinned human mesh and
articulation/shape parameters. Pure-PyTorch converted LOD1 archive24270756bytes
plus common archive241332bytes; official manifest supplies integrity. Use the
native MHR path withoutSMPL conversion, registration orPyMomentum installation.
Keep GPU runtime immutable; third-party sources/data isolated under models and
temporary packages under home.codex/tmp. CPU only until a concrete Nexo profile.

First milestone: load onCPU, generate a connected anatomical mesh, inspect
skeleton names/units and fit one observed person at presentation450s from the
same problem-frame dataset. Optionally compare210s for a less crowded example.
Maximum3sampled frames, no900s fitting campaign yet. Use confident observed
COCO joints, standing contact, silhouette and inherited camera calibration;
regularize unobserved joints/shape rather than claiming they were measured.
Motion extension after this static pilot: reuse at most16 existing pose samples
over3seconds around449..452s, fit one fixed-shape rig and bake75animated frames.
This is one model/motion pilot, not16independent shape reconstructions; no new
image inference/CUDA. Keep600sCPU/2.25GiBguard, source timestamps and uncertainty.
The original single-frame fit has jointRMS2.78%aftercontact but maskIoU73.1%,
below the85%exploratory goal. Independent reviewer allows a limited anatomical
volume demonstration only; no propagation to900s or claim of validated fit.
Do not render skeleton sticks as the delivered surface. Apply source-derived
illustrated colors to the fitted mesh; unseen parts visibly use an inferred
appearance. Preserve source and all earlier diagnostics.

Review22:36ART rejects the motion fit as satisfactory posture: although the rig
is connected, the final pose leans implausibly with poor foot support. Bounded
ablation on the SAME three keyframes: constrain spine twist/lean/bend and foot
roll/bend to the intersection of official bounds and±.22radians, with explicit
standing-prior regularization. This is the owner's standing assumption, not
measured anatomy. Preserve unconstrained-prior failures and compare actual
images; no900s propagation or new model inference. Still<=600sCPU/2.25GiB.

## Acceptance

- One head/torso/two arms/two legs in a connected articulated body with actual
  volume; inspect front,±15/30degrees and profile. Check limb fusions as well as
  detached fragments. Template topology alone is not a fit-quality measurement.
- Fit is distinguishable from a generic untouched T-pose. Overlay reprojection
  against source silhouette/joints; record errors and occlusions. Initial
  exploratory goals: silhouetteIoU>=.85, visible-joint error<=5%body crop height.
- Feet on the calibrated ground; no body or cast-shadow image in floor texture.
- Report body prior versus observations: hidden backs/limbs, bone lengths,
  neutral shape and scale are inferred/assumed, not a scan or identified person.
- CPUmodel/fit measurements include wall/RSS/bytes and cuda_initializedFalse;
  <=4GiBhost stage cap,<=600sCPU,<=500MBnew stage,10GiBdisk reserve. More CPU
  work requires a revised bounded slice, not hidden unlimited optimization.
- GPU use, if justified later, only via new Nexo-reviewed worker/lock/contract
  within6GB; no old attempt reset or concurrent inference with FE-008worker.
- Reviewer inspects actual resulting surface and source overlay before any
  claim that the anatomy/ghost problem is solved. No900s volumetric claim from
  this pilot. For later900s retain base meshes/rig and movement, target<1GB.

## Primary evidence

Official release metadata and README retrieved2026-11-23:
https://github.com/facebookresearch/MHR/releases/tag/v1.2.0
https://github.com/facebookresearch/MHR/blob/main/README.md
MHR45shape/204pose/72face parameters, CPU/GPU differentiable model. CodeApache2;
retain actual asset-license files from the pinned release. No unmeasured6GB
claim is derived from documentation.

## Final decision22:40ART

Use the hard-official-limits fit, not the standing-prior ablation. Three pose
keys, fixed neutral shape/scale,75interpolatedframes/3s: one127joint rig,
18439vertices/36874triangles. All vertices form one connected component with
no boundary/nonmanifold edges; vertex links were not separately checked. This
does not exclude anatomical interpenetrations.
The rig imposes volume and bone lengths; it does not recover hidden anatomy.

Keyframe maskIoUs74.34/73.22/75.92%, normalized jointRMS2.42/2.87/3.63% after
floor shift. These compare to model predictions, not human ground truth. The
standing ablation reduces some torso torsion but worsens mask agreement to
66.54/73.36/72.19%; it does not fix support or inclination. Reviewer explicitly
chooses the former as a critical volume demonstration, rejects satisfactory
movement reconstruction, and requires that warning before the viewer. No
further fitting round or900s body rollout follows from this diagnostic.

The native LOD1 archive is24.27MB but extracts to692136722bytes, plus4517218B
rig. Loaded fit processes measured~0.80GBRSS, CUDAinitializedFalse. Do not
confuse download compression with resident or installed size. Model/asset
license and pinned release/source hashes are retained externally; no weights
inGit. See docs/audits/2026-11-23-mhr-volume-motion.md for failed acceptance,
independent review, data paths and exact validation.
