# Specification-driven work

Status: exploratory workflow, requested 2026-10-25. Coordinator:
`@agente_coordinador`. Existing roles, skills and Agetor definitions remain in
place; this document does not activate a new orchestrator or change model IDs.

## Workflow

1. Record each requested behavior in a bounded spec before implementation.
   Include authority, inputs, outputs, non-goals, acceptance and verification.
2. Review the spec proportionally. Record decisions and unresolved questions.
   Independent model reviews run only with explicit user launch authorization.
   A concrete uncertainty can justify proposing a review, not launching it.
3. Mark a slice ready when its requirements and checks are actionable. Routine
   design decisions within authorized work do not require another approval.
4. Implement only that slice; run its agreed checks and retain evidence.
5. Review against acceptance and make an atomic local commit when authorized.
   Keep independent features and exploratory findings in separate commits.

Statuses: `draft` → `reviewed` → `ready` → `implemented` → `validated`.
An implemented feature is not validated merely because tests pass; video quality
and model claims need measured footage and manual review. Record `blocked` or
`inconclusive` for an experiment when evidence does not support acceptance.
Existing code is implementation evidence, not proof that a new spec is satisfied.
The initial Astra review and coordinator dispositions are recorded in
[review evidence](../audits/2026-10-25-sdd-review.md), followed by the Fable review.

| Spec | Scope |
| --- | --- |
| [UP-001](UP-001-local-upscaling.md) | Bounded local upscaling comparison |
| [HL-001](HL-001-match-and-personal-highlights.md) | Match score and separate match/personal highlights |
| [RP-001](RP-001-highlight-replays.md) | Replays in viewing exports |
| [MA-001](MA-001-exploratory-review-workflow.md) | Exploratory multiagent spec reviews |
| [LAN comparison delivery](lan-upscaling-comparisons.md) | Publish existing comparisons in Nexo's authenticated viewer |
| [Football detector pilot](football-event-pilot.md) | Bounded object-detection baseline before temporal event analysis |
| [Dewarped comparison](dewarped-upscaling-comparison.md) | Wide and local fisheye views with Lanczos and selected x2plus |
| [Ten-minute benchmark](ten-minute-fisheye-upscaling.md) | Earliest match, nominal 20:20–20:30, GPU codec/model measurements |
| [Fisheye validation and queue](fisheye-validation-and-queued-comparison.md) | Supersedes the rejected geometry; CPU review then one-hour queued wide/local comparison |
| [Match rosters](match-rosters.md) | Owner-supplied team lists, verbatim and parsed, under `docs/rosters/` |
| [HL-002](HL-002-candidates-viewer-and-zoom.md) | Audio review candidates, local match viewer with notes, and play zoom exercise |
| [HL-003](HL-003-key-plays-summary.md) | Key-play candidates with tentative tags for 38441618 |
| [HL-004](HL-004-owner-labels-for-training.md) | Owner marks and review spans as training labels; leave-one-match-out baseline |
| [FE-001](FE-001-fisheye-correction.md) | Library camera model, corrected viewer image, Lean proofs and metric calibration |
| [FE-003](FE-003-local-3d-reconstruction.md) | Local 3D reconstruction: MoGe2 over same-center rotations, local self-contained viewer |
| [TA-001](TA-001-synchronized-team-structure.md) | Synchronized video, top view, orbitable schematic 3D and provisional team-structure descriptors |
| [FE-007](FE-007-interactive-consensus-illustration.md) | Orbitable observed consensus surfaces with illustrated current-frame appearance; owner team corrections |
| [FE-008](FE-008-standing-connected-full-window.md) | Connected standing illustrated people and separate clean ground over the complete900s |
| [FE-009](FE-009-articulated-body-volume-pilot.md) | Bounded articulated anatomical volume/motion pilot; posture and contour acceptance failed |
| [FE-010](FE-010-feet-temporal-continuity-ball.md) | Preserve feet and test motion-checked silhouette continuity with a source-checked ball marker; partial12scomparison |
| [FE-002](FE-002-isometric-view.md) | Bounded view without perspective: pitch on the ground, players as upright cards |

## Review and execution ownership

The coordinator owns specs and Git integration. Requested reviewers receive a
small read-only contract, explicit spec paths, an exact model ID and a bounded
question. Count the coordinator toward the two-agent limit; reviews therefore
run sequentially. Reviewers do not run GPU jobs, edit files or launch agents.
One command worker owns the GPU and one reserved output directory at a time.
Never silently substitute an unavailable model. Configuration is not launch
authorization. Preserve unrelated work and existing staging.

Each task records its spec ID/revision, allowed paths, model/device, acceptance,
verification commands, results and artifact paths. Keep sources in
`docs/SPECIFICATIONS.md`; keep machine configuration and evidence in English.
Store source media, models and exports in the configured external data root;
all temporary files, staging, caches and transient logs stay under
`~/home.codex/tmp`, per the user's overriding workspace policy.

No production multiagent runtime, provider connection, background scheduler,
paid balance use or full-match processing is introduced by this exploratory work.
