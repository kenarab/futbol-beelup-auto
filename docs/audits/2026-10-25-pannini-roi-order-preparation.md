# Pannini ROI operation-order pilot preparation

Authority U19. Input code30cab69 plus this scoped implementation; spec precedes
implementation. Three CPU-selected frames PTS900.48/1200.64/1470.647 from the
original35379808 video (preserved full source hash reused, not rehashed now).
Exact commands/PTS/PNG hashes in external inputs.json and tracked config.
The first extracted PNG exactly matches the previous inspected source hash.

ROI x320/y140/w640/h360 within Pannini138canvas1280x720/cy100, about76degrees
horizontal span. Reviewed CPU previews contain central players; third moment's
action approaches the right edge. Fixed viewport, no ball tracking or identity
claim. Native previews use OpenCV bicubic; planned queued methods hold Torch
bicubic CUDA fixed (interpolation equivalence is not presumed).

Three targeted tests passed1.483s: global tile/input anchoring yields exact
synthetic A/B viewport equality (15full vs6selected blocks); inverse-map/pixel-
center/crop support consistency; actual SIGTERM in CPU child both during tiles
and after final output preserves cancelled checkpoint. Environment --check
validated Python/package versions, isolated-package file fingerprints, three
frame hashes, geometry and x2plus hash without initializing CUDA. No package
installation or GPU/model invocation occurred.

Distinct reviewer Codex gpt-6-astra first identified missing final cancellation
guard and late deadline/checkpoint. Fixed: process clock before NumPy/preflight,
internal580s deadline leaving10s of590profile for checkpoint/teardown; checkpoint
before Torch/Spandrel, guard after model load and before completed; early
sys.dont_write_bytecode=True. Reviewer confirmed no blockers in corrected delta.
Profile argv keeps Python+entrypoint (Nexo requires entrypoint as argv0/1).
Actual CUDA compatibility/resources/quality remain unverified until queued run.

Nexo contract read at HEAD01bcf8ef24a1fff9662295dbc81225032a988ba1; docs SHA
21e58418769fd869c79f06711633e66f09f81c0288ec7862ec3e4718b13c0034.
Owner confirms no alternate-worktree support: root/HEAD exact and tracked tree
clean required. Pre-existing U4/U5 source mappings and two archive audits were
preserved; user asked asynchronously to authorize their independent documentary
closure. No response or elapsed time is treated as approval. The proposal stays
not_submitted, revision null until clean HEAD and Nexo registration. Do not change
GPU policy from Futbol or submit a different/unreviewed model or worker.

This report publishes CPU preparation only, explicitly no x2plus results yet.
HTML template: experiments/reports/pannini-roi-preparation-20261025.html.
External inputs/previews under <data>/outputs/pannini-roi-inputs-20261025-35379808/;
preparation report under <data>/outputs/pannini-roi-preparation-20261025-35379808/.
Transport review/verification evidence follows separately. Prior reports retained.

Nexo publication commit7733d4e. Separate read-only gpt-6-astra delivery review
confirmed seven regular files/hashes/8MiB bounds and clear CPU-only status.
One coordinated project-files.service reload; TLS check at 2026-10-25T21:50:20-0300
passed: root/overview/catalog200, seven exact file hashes200, unauth401, unknown
404 and old artifact200. Previous reports preserved; no viewer code changed.
Proof: ~/home.codex/tmp/pannini-roi-order-20261025/published-preparation-verification.json.
URL: https://192.168.1.99:8870/media/futbol-pannini-roi-order/report.html.
No change in GPU state is implied by web publication. The question requesting
separate closure of the earlier two archive audits/source mappings is unanswered
at this checkpoint; explicit approval is required before that separate work.

## U20 authorization and clean-checkout closure

The owner explicitly instructed applying the clean checkout to run the prepared
tests. Closed U4 audit/source mapping in2a3185d and U5 partial archive/research
audit/source mapping in9bef30b; no video/catalog writes or historical decode
rerun. The pending question above is superseded, not an ongoing permission gate.
The untracked Nexo-owned monitoring notice is retained; the dispatcher checks
tracked files only. Freeze the final tracked clean revision while the pilot runs.
Exact profile JSON/request/status and measured GPU outcome will be saved under
the task temporary root and external outputs, then reconciled after execution.
