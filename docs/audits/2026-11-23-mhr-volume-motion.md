# Anatomical volume and short-motion pilot: reviewed failure of posture

Date2026-11-23, final review22:40ART. Continues the owner's request for joined
human bodies/four limbs and an independent3D/scanning critic. FE-009 is a bounded
CPU experiment, not the900s articulated-body delivery. No CUDA was invoked here.

## Concrete advance and failed acceptance

MHR supplies a real anatomical surface and skeleton instead of a uniformly
extruded image silhouette. The pilot fits one neutral shape to three observed
poses at sourcePTS1349.145/1350.095/1352.095, presentation449.0394877/450/452.0010672.
These are precomputed observations from FE-008, not three new image inferences.
Three keys are interpolated to75frames/3seconds using fixed-shape, fixed-scale
rig parameters. Their correspondence is provisional: local track7 fragments
and ends at24; two intermediate samples are ambiguous/missing. No confirmed
player identity or team attribution follows.

The mesh has18439vertices/36874triangles, one connected component, no boundary
or nonmanifold edges, finite vertices and valid indices. These topology checks
do NOT prove absence of body self-intersection, realistic posture or recovered
hidden anatomy. Fixed rig bone-length variation over75frames is<0.000001m from
floating-point arithmetic, not measured anatomy. Neutral shape, hidden back,
bone lengths and global scale are prior assumptions. Linear skinning is used
without pose correctives. Approximate court calibration is inherited.

Official joint bounds are hard-clamped;0violations at each fit key. Nevertheless
the final pose is visibly over-inclined with implausible feet/support. Fits have
maskIoU74.34/73.22/75.92%, below the85%exploratory goal, against predicted masks
rather than human ground truth. After ground shift, normalized keypointRMS is
2.42/2.87/3.63%. A~3.4cmminimum-vertex lift is not validated plantar contact.

One bounded standing-prior ablation on these same three keys restricted spine
and foot parameters to±.22radians intersected with official bounds. It reduces
some torso torsion but still fails support and worsens maskIoU to66.54/73.36/
72.19%. The independent reviewer explicitly rejects adopting it as an overall
improvement. Preserve it under standing-fit-* and standing-motion-bake-01;
do not repeat an unchanged fitting campaign or roll either variant over900s.

## Independent rendered-result review

Role: .agents/roles/reconstruction-3d-review.md, explicitly requested by owner.
Read-only existing reviewer; exact inherited model identifier is unverified,
not represented as Fable/Astra. It inspected front/profile/end/volume captures
and source crop, not only tests. Its final decision: publicable as a critical
volume/articulation experiment, NOT satisfactory motion reconstruction. No
visible detached limbs in reviewed views; collisions/support remain unverified.

Adopted presentation corrections: normal material initially exposes volume;
RGB is unlit/experimental because depth self-occlusion is not solved. No second
lighting is added to captured RGB. Source crop is explicitly fixed at the
central pose. Framing uses the whole trajectory so the endpoint stays visible.
Warning BEFORE viewer states posture and support still fail and this is not
a reconstructed play. A full900s diagnostic is linked separately.

## Pinned assets, execution and sizes

Official facebookresearch/MHR v1.2.0, commit
ff84eb4e163acf08dee733da475a43c3254a9233. Apache2license retained and included
as license.html in curated report. Native pure-PyTorch path, CPU/LOD1; no SMPL,
PyMomentum installation or package/environment modification.

Archive LOD1:24270756B,
SHA2ce8cb91de90873ec80813a0c587344738496819ba3f09fefbc5393c40dc6e2e.
Extracted assets/lod1.npz:692136722B,
SHAc49cbd7cb05938c9c650b8f52a267769b23eb3a901c4eba272a66336eedebef4.
Rig4517218B,SHA58edb549bda280c0f42a991b5d7f623cf5193c95afc524b252bf0c546de276b7.
The compressed download is not installed/resident size. Actual CPUfit process
peakRSS~0.80GB. Fit-run-03 wall10.535s; endpoint fits3.638/3.553s;75frame mesh
bake0.888s. These are small-pilot measurements, not900s extrapolation promises.
All record CUDAinitializedFalse. Buffers write a few files/chunks; no per-row
fsync. Per-process IO retained in metrics; guard600s/2.25GiB for currentCLI.

External model root: home.codex/data/futbol-data/models/football/mhr-v1.2.0.
Experiment root: home.codex/experimentos/futbol-beelup-auto/mhr-body-20261123.
Fits fit-run-03,motion-fit-00,motion-fit-15; motion-bake-01; inputs under
motion-targets-01 and motion-keys-01. Earlier fits/failed ablation retained.
No weights, media or credentials inGit.

Selected final report report-loop-final:18113836B, manifestSHA
51300060f114afe0741579bc354d58a485db0fcf6add8fb426b0795d58c56e15.
Binary MHRFIT01 carries worldXYZ/RGB/triangles. Three MHRANM01chunks each carry
25same-topology positions and modeled times; every file<8MiB. Estimated stored
geometry arrays~17.7MB excluding browser/renderer/framebuffers, not a hard quota.
75generated frames do not mean75observed poses. No current body/shadow floor
texture is used in this body-volume pilot; its ground is an untextured plane.

For comparison only: full-window FE-008GPUsegmentation/pose took956.4sworker;
trapezoidal integration of sampled board power gives30.38Wh. This is observed
GPUboard energy including baseline, not whole-PC or monetary cost and not the
runtime/cost of satisfactory900s body reconstruction.

## Checks

Python unittest experiments/test_mhr_interchange.py:4passed, rejects truncated
target headers/records and trailing/truncated sequence frames before model
imports. AST checks passed all5new/changed Python adapters. node --check passed
mhr_probe_viewer.js, standing_viewer.js and check_consensus_viewer.mjs.
Rust30tests passed (FE-008 geometry/core and private target export).

Final Chromium evidence home.codex/tmp/mhr-volume-20261123/chrome-loop-final:
18439vertices/36874triangles drawn, camera orbit, profile and unlit RGB toggle,
75frame seek/play, end-of-motion encuadre and camera persistence, noJSexceptions.
Warning/caption and actual surface independently reviewed; functionality passes,
posture/support/contour acceptance fails. Manifest-only metadata later adds
source keys/units/client-memory estimate without changing any rendered resource.
Nexo handles authenticated publication; local Chrome is not HTTPSplayback proof.

Final viewer regression22:47ART: clamp to2.96 prevented the3sloop from ever
wrapping at normal refresh intervals. Keep the final frame through2.999999s;
playback wraps at3s. Chromium starts at2.96 and verifies it returns to(.3,1)s
after600ms. Geometry, source frames and independent quality verdict unchanged.
Earlier curated manifest e44f55…ba5 is preserved as superseded, not modified.

## Authenticated local publication

Nexo reports verified publication of the full diagnostic and selected pilot:
https://192.168.1.99:8870/media/futbol-standing-reviewed-20261123/index.html
and https://192.168.1.99:8870/media/futbol-mhr-body-pilot-20261123/index.html .
Publication6d3dd0d, MHRloop replacement2b344d0; same groups under Fútbol/reports.
Standing manifest2f24df…b36a and final MHR51300060…6e15 matched curated copies.
Nexo checked HTTPS/hash/MIME/authentication/CSP/ranges; this session did not
repeat those transport checks or claim HTTPSvisual acceptance. Previous MHR
copy preserved. No further inference or quota changes. Neither publication
changes the failed posture/anatomy verdict or completes900s articulated bodies.
