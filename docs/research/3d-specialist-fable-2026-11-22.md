# Fable literature report: fixed fisheye and articulated people — 2026-11-22

Generated specialist research report; public technical brief only, no private
repository source/media/results sent. Requested model fable, main response
claude-fable-5-2; CLI also reports claude-haiku-5-5 usage with no per-call attribution
in the retained summary. One CLI invocation,325.324seconds,50turns. No additional
agent was explicitly launched by the coordinator. No quota percentage available.

The first private-context launch was blocked by automatic approval review before
process creation. This successful invocation used a new public-only brief and
WebSearch/WebFetch tools, no filesystem/shell/MCP/GPU access. Context and result
hashes plus provenance are in the adjacent review JSON/audit. It is a literature
review, not an independent code audit. The [V]/[M] access labels below are the
specialist's own; the coordinator independently checked the core UniK3D,
360MonoDepth and GVHMR primary pages, not every bibliography item or licence.
Treat uncrosschecked recommendations as candidates, not adopted requirements.

---

# Single stationary fisheye camera, sport scenes: what is observable, what to try first, and a bounded pilot

Nothing was run or measured for this report. Every runtime-memory figure for the RTX 3060 is unmeasured. Facts are tagged **[V]** when I fetched them from the primary page this session, and **[M]** when they come from standard literature I did not re-fetch; check the **[M]** ones before relying on them.

## 0. Ranked decisions

| # | Decision | Key assumption | Basis |
|---|---|---|---|
| D1 | Treat all crops of one frame as one camera. Store one range per calibrated fisheye ray, never a union of per-crop point clouds. | Crops are pure rotations about the fisheye centre. | Rotation-only homography has no depth term (§1); 360MonoDepth is the precedent for align-then-blend in a single spherical domain. |
| D2 | Calibrate the fisheye once with a Kannala-Brandt-type model. Use Euclidean range ρ, not z-depth, everywhere. | Lens and mount are fixed. | z-depth depends on the crop axis and is undefined at θ ≥ 90°. |
| D3 | Define the world frame by the field (known line dimensions) and estimate one camera-to-field pose for the whole clip. Do no per-frame registration. | The camera really is stationary; verify it. | Per-frame registration of a static camera can only absorb error, hiding drift. |
| D4 | Place people by foot-ray and ground-plane intersection plus a body model, not by monocular depth on person pixels. | Feet visible and on the ground; plane known. | Depth scale for an independently moving object is unobservable without a prior (§1). |
| D5 | If a new depth pass is needed, first try a model that takes the fisheye camera directly (UniK3D-S), then a small perspective model with known FOV on crops (MoGe-2 ViT-S, Depth Anything V2-S). | Licence permits (UniK3D is CC BY-NC). | Removes the crop-fusion problem instead of filtering its symptoms. |
| D6 | Defer dynamic-scene optimisation (Shape of Motion, MonST3R, CUT3R, MegaSaM) and per-person neural avatars. | — | They mainly solve camera motion, which is known here; the DyCheck evidence says monocular multi-view signal is weak. |
| D7 | Use VLMs only for bounded yes/no or count questions, calibrated first on seeded synthetic defects. | — | BLINK and VSI-Bench show weak spatial perception. |

## 1. What is identifiable (Q1)

**Camera model.** Under Kannala-Brandt, a ray at angle θ from the optical axis lands at radius r = f·θ_d, with θ_d = θ(1 + k₁θ² + k₂θ⁴ + k₃θ⁶ + k₄θ⁸) **[M]**; this is the OpenCV fisheye form, whose documentation page returned HTTP 403 this session. Calibration gives a unit ray b(u) per pixel.

**Reprojection of one frame.** A virtual crop with rotation R_c and intrinsics K_c sees u_c ∼ K_c R_c b. Between two crops, u_j ∼ K_j R_j R_iᵀ K_i⁻¹ u_i. Depth does not appear, so there is no parallax **[M: Hartley & Zisserman]**.
- Any range assignment ρ(b) > 0 reprojects exactly onto every crop of that frame. A "3D-looking" reprojection, or a re-render from the source centre, therefore validates nothing about depth.
- For a point X = ρ·b, ρ is identical in every crop, but z_c = ρ·(R_c b)_z differs per crop.

**Physically valid uses of same-centre overlapping crops:**
- Resolution and FOV management for pinhole-trained networks.
- Test-time augmentation: independent estimates of the same ρ(b), which give a prior-uncertainty measure (not accuracy).
- A network self-consistency diagnostic.
- An exact convention regression test, since overlap residuals must be zero for a correct pipeline on synthetic input.

They are not usable for triangulation, scale recovery, or "novel views".

**Static environment.**
- Observable: ray directions, and the camera-to-field pose from field markings of known dimensions, which gives the metric ground plane.
- Observable in principle: 3D lines project to great circles, so nᵀb = 0 residuals test the calibration without any depth.
- Prior only: range of anything off the known plane (stands, fences, trees), unless its dimensions are known.
- Unknown: all occluded or back-facing surfaces.

**Moving bodies.** For a rigid part with pose (R_o(t), t_o(t)), the image is x = π(R_o X + t_o). This equals a camera moving at centre −R_oᵀt_o in the object frame, so turning or translating gives a real object-relative baseline. Three limits apply:
1. **Per-object scale gauge.** (X, t_o) → (λX, λt_o) leaves the images unchanged, independently per moving object and independently of the background (the multibody SfM ambiguity **[M]**). It is fixed only by ground contact, body-size priors, or known objects.
2. **Articulation.** Rigidity holds per limb at best. Each limb covers few pixels for distant players, so non-rigid SfM is ill-conditioned **[M: Bregler et al. 2000]**. A parametric body model is the prior that makes it tractable.
3. **Time is confounded with viewpoint.** Surfaces revealed by a turn are observed at a different pose. Fusing them needs correct articulated correspondence, otherwise the result is a hallucinated surface.

**Ground-contact range and its sensitivity.** With camera height h and a foot ray at depression angle φ, ρ = h / sin φ. Then δρ ≈ (ρ²/h)·cos φ·δφ. At h = 6 m and ρ = 40 m, a 1 mrad ray error gives about 0.27 m (an illustrative calculation, not a measurement). Far players are dominated by calibration and foot-localisation error.

## 2. Methods to try first (Q2)

**Calibration.**
- Preferred: a classical target calibration with the Kannala-Brandt model if the camera is accessible **[M]**.
- Otherwise: field-line constraints. AnyCalib (ICCV 2025) regresses per-pixel rays and supports Kannala-Brandt **[V]**. Use it as an initialiser only; its licence was not checked.
- Broadcast field-registration tools are pinhole-oriented. PnLCalib reports failures on extreme-distortion in-goal fisheye shots, and TVCalib optionally fits only k₁, k₂ (both from search snippets, not full text). Do PnP on unprojected rays against the field model instead.

**Single-image geometry, competing options:**
- **UniK3D** (CVPR 2025 per the repository; the arXiv page lists no venue). It accepts Pinhole, OPENCV, Fisheye624, MEI and Spherical cameras and outputs points, rays and "metric depth" **[V]**. The README does not say whether "depth" is z or range **[V: unstated]**; test this before use.
- **MoGe-2.** Metric point maps with optional known `fov_x`, and ViT-S/B/L variants **[V]**. Its panorama script splits, infers and "combines" views; it is labelled experimental and the merge is undocumented **[V]**.
- **Depth Anything V2-Small.** Relative depth only. The metric variants are capped at 20 m indoor and 80 m outdoor **[V]**, a domain mismatch for a pitch seen from a fisheye.
- **Depth Anything 3.** Small, Base, Metric-Large and Mono-Large are Apache-2.0. The metric model computes depth = focal·output/300 **[V]**, so it is explicitly pinhole-focal dependent.
- **Metric3D v2.** BSD-2 code, needs a focal length, no fisheye mention **[V]**.
- **Depth Pro.** Metric with focal estimation; the licence is not named on the README **[V: unknown]**.

**Multi-crop consistency.** 360MonoDepth (CVPR 2022) projects to tangent images, aligns with deformable multi-scale alignment, then blends in the gradient domain **[V]**. This is the principled reference for §3.

**Multi-view feed-forward models (VGGT, MASt3R, CUT3R, DA3 any-view).** Feeding them same-centre crops is a zero-baseline input. Their behaviour there is unverified; treat it as an ablation at most.
- VGGT checkpoints need an access form, and the original checkpoint is non-commercial **[V]**.
- MASt3R is CC BY-NC-SA plus its training-dataset licences **[V]**.
- CUT3R is CC BY-NC-SA **[V]**.

**Human pose and mesh.** Off-the-shelf HMR assumes pinhole person crops.
- Make a person-centred virtual perspective crop by pure rotation (exact, see §1). Run HMR, then rotate the result back by R_cᵀ.
- CLIFF (ECCV 2022) documents why this matters: cropping discards location, so global rotation in the camera frame is unreliable **[V]**.
- Candidates:
  - **GVHMR** (SIGGRAPH Asia 2024): gravity-aligned per-frame estimates, with a `-s` flag to skip visual odometry for static cameras **[V]**.
  - **4D-Humans/HMR2.0**: MIT code, needs a separately registered SMPL download **[V]**.
  - **NLF** (NeurIPS 2024): MIT code, models for "noncommercial research use" **[V]**.
  - **SAM 3D Body**: 631M/840M parameters, gated, SAM License **[V]**.
  - **TRAM**: its SLAM stage is unnecessary here **[V: abstract]**.
- Gap: my search found fisheye HMR only for egocentric rigs (Fish2Mesh, ICCV 2025). I found no third-person fisheye HMR benchmark.
- WorldPose (ECCV 2024) is the closest sports ground truth, but it uses broadcast cameras, and I did not check its access terms.

**Dynamic-scene methods (deferred).** MonST3R, Shape of Motion and MegaSaM all target moving-camera video **[V: abstracts]**. DyCheck (NeurIPS 2022) shows a 1–2 dB masked-PSNR drop without multi-view cues and 4–5 dB with complex motion **[V]**. A stationary camera with small articulated players is the unfavourable regime.

**Quantitative validation targets.** SoccerNet-Depth (CVPRW 2024) is synthetic (game engines), has relative-scale ground truth and is not fisheye, per search snippets. It is useful only for a sanity ranking of the depth models.

## 3. Why people get duplicated or radially scattered (Q3)

Because all crops share a centre, any disagreement between crops about the same pixel is purely along the ray. This gives a diagnostic. Radial duplicates mean range disagreement (mechanisms 1–5 and 7). Tangential offsets mean ray disagreement (6, or frame-time mismatch).

1. **z versus range.** Aligning z-depths with one scalar leaves a factor cos α_j / cos α_i that varies across the overlap.
2. **Scale-only alignment of affine-invariant output.** If the network gives d = s/z + t, ignoring t gives a depth-dependent error **[M: MiDaS, Ranftl et al.]**. The fit is dominated by turf, so people land off the turf-consistent range.
3. **Context dependence.** Each crop predicts a different person-to-ground relative depth. No per-crop scalar fixes this, and a union keeps both copies.
4. **Silhouette mixing.** Interpolated or smoothed depth at occlusion boundaries gives streaks along rays.
5. **Robust-fit dominance.** People are a tiny pixel fraction; the alignment never sees them.
6. **Predicted rays used instead of calibrated rays.** If the model estimates FOV per crop (MoGe does unless `fov_x` is given **[V]**), its points are not on the true rays.
7. **Independent metric scales per crop** from metric models.

**Principled alternatives to filtering or compactness heuristics:**
- **(a) Ray-domain fusion.** Solve for per-crop log-scales a_i (plus shift where the output is affine) by minimising Σ_{i,j} Σ_{b∈Ω_ij} w·ψ(log ρ_i(b) + a_i − log ρ_j(b) − a_j) with Σa_i = 0. Then produce one ρ per ray.
- **(b) Instance ownership.** Each segmented person takes its range from exactly one crop, the one where it is most central. Feather seams only where the residual is small; never average across a discontinuity.
- **(c) Deformable alignment and gradient-domain blending** (360MonoDepth).
- **(d) No crops.** Use a camera-aware model on the fisheye frame (UniK3D).
- **(e) Replace person depth** by plane contact and a body model (D4).

**Ablations.** Change one factor at a time on the same frames.

| ID | Factor | Levels | Distinguishes |
|---|---|---|---|
| A1 | Depth convention | z / range | Mechanism 1 |
| A2 | Alignment | scale / scale+shift / global log-scale | 2, 5 |
| A3 | Fusion | union / per-ray median / instance ownership | 3 |
| A4 | Rays | model-predicted / calibrated (FOV supplied) | 6 |
| A5 | Boundary handling | none / mask-eroded | 4 |
| A6 | Input | crops / direct fisheye | Crop pipeline as a whole |
| A7 | People | depth / plane contact / HMR + contact | Depth prior vs geometric anchor |

Report these metrics per class (turf, people, other):
- overlap log-range residual;
- range bimodality per instance mask (the duplicate indicator);
- radial versus tangential displacement of duplicate pairs;
- foot-to-plane distance.

## 4. Scale, coordinates, masks, temporal handling (Q4)

- **Coordinates.** One field frame, one camera pose, and one calibration for the clip, stored with hashes. Assert stationarity by tracking fixed line features and reporting their pixel drift, rather than correcting it silently.
- **Scale.** Anchor to the field plane. If a learned scale is used, estimate it once on a pooled static background and freeze it. If a per-frame scale a_t is computed at all, log it as a time series next to the frozen-scale output; its variance is the drift that registration would have hidden.
- **Static mask.** Use a temporal median background plus instance segmentation (SAM 2.1 is Apache-2.0 **[V]**). Known failures: shadows segment as foreground, and stationary players (goalkeepers) fade into the background.
- **Turf.** Monocular depth on turf is a prior over a near-planar, low-texture surface. Use the line-derived plane and report the depth-versus-plane residual instead.
- **Time.** Keep source presentation timestamps as the key; never re-index by output frame count.

**Needs real held-out observations:**
- Metric error on field landmarks excluded from calibration.
- Off-plane known dimensions, such as goal frame height.
- Players' known heights.
- A second-viewpoint photo or any surveyed points. This is the only test of unseen-surface or novel-view claims.

**Self-consistency only:**
- Cross-crop residuals and temporal stability.
- Source-view reprojection, which is trivially perfect.
- Plausibility of body heights (a check on the prior).
- VLM judgments and visual appeal.

## 5. Candidates for a 12 GiB RTX 3060 (Q5)

No source reports runtime VRAM on an RTX 3060, so compatibility is **unmeasured** for every row. Checkpoint size on disk is roughly parameters × bytes per parameter; that is a derived lower bound, not a download size, and is distinct from peak VRAM, which also depends on resolution, tokens and batch. Admitted memory under the scheduler may be below 12 GiB, so measure the peak in the pilot.

| Model | Role | Params [V] | Code / weights licence | Gating | Notes |
|---|---|---|---|---|---|
| UniK3D ViT-S | Direct fisheye metric 3D | 35.4M | CC BY-NC 4.0 "software"; weights not separately stated; no HF licence tag | None seen | Non-commercial; z/range convention unstated |
| MoGe-2 ViT-S-normal | Crop point maps, known FOV | 35M | MIT code; HF tag MIT | None seen | ViT-B 104M and ViT-L 326M also exist; vendor latency of 60 ms is for ViT-L on an A100 or 3090, not a 3060 |
| Depth Anything V2-Small | Relative-depth baseline | 24.8M | Apache-2.0 | None seen | Base and Large are CC BY-NC |
| DA3-Small / Base | Relative depth, pose | 0.08B / 0.12B | Apache-2.0 | Not checked | Pinhole assumptions |
| Metric3D v2-S | Metric depth, normals | Not stated | BSD-2 code | Not checked | Needs focal length |
| SAM 2.1 tiny | Masks, tracking | 38.9 "Size (M)" | Apache-2.0 | None seen | — |
| GVHMR | World-grounded HMR | Not stated | Licence not shown on README | Body-model files not verified | SMPL licence is non-commercial with no redistribution **[V]** |
| 4D-Humans | Per-frame HMR | Not stated | MIT code | SMPL registration | ViTDet detector |
| NLF | Pose and shape | Not stated | MIT code; models non-commercial research | Not checked | Distortion inputs not documented on README |
| SAM 3D Body | HMR | 631M / 840M | SAM License | Access request | Likely the heaviest of the small set |
| Florence-2-base | Detection, captions, grounding | 0.23B | MIT | None seen | Smallest VLM-like option |
| SmolVLM2-2.2B | Bounded VQA | ~2.2B | Apache-2.0 | None seen | Vendor states "5.2GB of GPU RAM for video inference" (not on a 3060) |
| moondream2 | VQA, pointing, counting | 2B | Apache-2.0 | None seen | — |
| Qwen3-VL-4B | Stronger VQA | 4B (BF16) | Apache-2.0 | Not stated | About 8 GB of weights (derived); probably needs quantisation to coexist with anything else |

All of these run locally with no paid API. Whether the non-commercial entries (UniK3D, NLF models, SMPL, MASt3R, CUT3R, original VGGT) are usable depends on your intended use, which only you can settle.

**VLM use.** Ask only questions with checkable answers, for example "how many people in this crop?" or "is the same person drawn twice in image B but not A?". First measure the hit and false-alarm rate on renders with synthetically injected duplicates. BLINK (ECCV 2024) reports the best models at about 51% against 95.7% for humans, and VSI-Bench names spatial reasoning as the bottleneck **[V]**. Never take distances from a VLM.

## 6. Smallest useful next experiment (Q6)

**Stage 0: reuse existing arrays and images, no GPU.**
1. Synthetic convention test: an analytic plane plus a few capsules, pushed through fisheye → crops → fuse. Residuals must be zero. Inject the z/range error (A1), a disparity shift (A2), and a per-crop person offset (A3), and confirm each produces its predicted signature.
2. On stored per-crop outputs for 20–50 frames of one clip, compute overlap log-range residual maps split by class, and the radial/tangential decomposition of duplicate pairs.
3. Re-fuse with ray-domain global log-scale plus instance ownership (no new inference). Compare duplicate counts against the union baseline.
4. Fit the field plane from lines and compute foot-ray ranges. Compare with depth-derived person ranges and check held-out landmarks.
5. Compare frozen against per-frame scale and plot a_t.

Decision rule: if steps 1–3 remove the duplicates, the cause was fusion or convention, and no new model is needed.

**Stage 1: only if residuals stay structured after Stage 0.** Run one pass of one model on the same 20–50 frames: UniK3D-S on the fisheye frame with the calibrated camera, or MoGe-2 ViT-S on person-centred crops with `fov_x` if non-commercial terms are unacceptable.
- Pin the code commit, weight file hashes and container or runtime.
- Pre-stage weights and run with the hub in offline mode.
- Use one GPU worker and record peak allocated VRAM.
- Launch from the Rust CLI as an external Python worker with a manifest.
- Write outputs in buffered blocks with per-frame source timestamps.
- Use a local or loopback viewer with no uploads.
- No training and no full game.

**Expected failure cases to record, not filter:**
- Small players: too few pixels for depth or HMR.
- Jumps and slides: these break the contact assumption. Flag them rather than force feet to the plane.
- Shadows in masks.
- Featureless turf.
- Player-on-player occlusion: ownership ambiguity and missing feet.
- Unseen body sides: body-model output is a prior, so label it as such.
- No true novel view: do not report rendered-view quality as 3D accuracy.

## 7. Bibliography mapped to decisions

| Source | Year | Supports | URL |
|---|---|---|---|
| Kannala & Brandt, generic fisheye model (TPAMI) | 2006 | D2 | https://pubmed.ncbi.nlm.nih.gov/16886867/ |
| Rey-Area et al., 360MonoDepth | 2022 | D1, §3 | https://arxiv.org/abs/2111.15669 |
| Piccinelli et al., UniK3D | 2025 | D5 | https://arxiv.org/abs/2503.16591 · https://github.com/lpiccinelli-eth/UniK3D |
| MoGe / MoGe-2 repository | 2024–25 | D5, A4 | https://github.com/microsoft/MoGe |
| Depth Anything V2 | 2024 | Baseline | https://github.com/DepthAnything/Depth-Anything-V2 |
| Depth Anything 3 | 2025 | Alternative | https://github.com/ByteDance-Seed/Depth-Anything-3 |
| Metric3D v2 | 2024 | Alternative | https://github.com/YvanYin/Metric3D |
| Depth Pro | 2024 | Alternative | https://github.com/apple/ml-depth-pro |
| Tirado-Garín & Civera, AnyCalib | 2025 | D2 initialiser | https://arxiv.org/abs/2503.12701 |
| PnLCalib; TVCalib | 2024–26; 2022 | D3 limits | https://arxiv.org/pdf/2404.08401 · https://arxiv.org/pdf/2207.11709 |
| Li et al., CLIFF | 2022 | Person-centred crops | https://arxiv.org/abs/2208.00571 |
| Shen et al., GVHMR | 2024 | D4 | https://arxiv.org/abs/2409.06662 · https://github.com/zju3dv/GVHMR |
| Wang et al., TRAM | 2024 | Contrast | https://arxiv.org/abs/2403.17346 |
| Sárándi & Pons-Moll, NLF | 2024 | Alternative | https://arxiv.org/abs/2407.07532 |
| 4D-Humans; SAM 3D Body | 2023; 2025 | Alternatives | https://github.com/shubham-goel/4D-Humans · https://github.com/facebookresearch/sam-3d-body |
| SMPL licence | — | Licence limit | https://smpl.is.tue.mpg.de/modellicense.html |
| Fish2Mesh | 2025 | Fisheye-HMR gap | https://arxiv.org/abs/2503.06089 |
| Jiang et al., WorldPose | 2024 | Validation data | https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/02927.pdf |
| Leduc et al., SoccerNet-Depth | 2024 | Validation data | https://github.com/SoccerNet/sn-depth |
| Gao et al., DyCheck | 2022 | D6 | https://arxiv.org/abs/2210.13445 |
| MonST3R; Shape of Motion; MegaSaM; CUT3R | 2024–25 | D6 | https://arxiv.org/abs/2410.03825 · https://arxiv.org/abs/2407.13764 · https://arxiv.org/abs/2412.04463 · https://arxiv.org/abs/2501.12387 |
| VGGT; MASt3R | 2025; 2024 | Zero-baseline ablation, licences | https://github.com/facebookresearch/vggt · https://github.com/naver/mast3r |
| SAM 2 | 2024 | Masks | https://github.com/facebookresearch/sam2 |
| BLINK; VSI-Bench | 2024 | D7 | https://arxiv.org/abs/2404.12390 · https://arxiv.org/abs/2412.14171 |
| Qwen3-VL-4B; SmolVLM2; moondream2; Florence-2 model cards | 2024–25 | D7 candidates | https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct · https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct · https://huggingface.co/vikhyatk/moondream2 · https://huggingface.co/microsoft/Florence-2-base |

## 8. Explicit gaps

- No VRAM or latency figure exists for any candidate on an RTX 3060; the pilot must measure it.
- UniK3D's "depth" convention and weight licence are unstated on the pages I read.
- GVHMR's licence and body-model requirements, NLF's distortion inputs, Depth Pro's licence text and WorldPose's access terms were not verified.
- These are cited from memory without a fetched primary page: Hartley & Zisserman, MiDaS scale-shift alignment, multibody and non-rigid SfM ambiguities, and the exact OpenCV fisheye equations.
- I found no evidence on how multi-view feed-forward models behave on zero-baseline crop sets, and no third-person fisheye sports benchmark with 3D ground truth.
- Recovering unseen body surfaces from this setup remains an open problem. Anything rendered there is a prior.
