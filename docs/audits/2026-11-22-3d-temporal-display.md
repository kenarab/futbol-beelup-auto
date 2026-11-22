# Temporal3D display correction — 2026-11-22

Authority: owner asks @agente_coordinador to continue3D; bounded spec
FE-003-temporal-viewer-scale.md preceded the patch. Reused eight saved MoGe2
ViT-L9-view NPZ/JSON pairs938–941.5s; no new neural/GPU inference or model load.
Original calibration/viewer/roster working edits were preserved.

CPU diagnosis: old exporter divided every frame by its own display-cloud median
radius. Across the eight existing frames, that normalizer changed-22.355% to
+25.605% relative to the first. It depends on geometry and selected/trimmed points;
this is not a verified metric-depth error. A low-RGB-change subset had155658
pixels, radial median ratios0.7862–1.2914; this automatic proxy is not a manually
verified background mask, and saved arrays already include per-view alignment.

Patch: first available requested frame defines one normalization radius per model
for the whole sequence; first per-view depth-color limits also remain fixed.
Exported metadata stores raw median/reference and requested source reference time.
Default viewer uses fixed scale; optional per-frame scaling is labeled presentation
only. Scene axes/camera remain inherited; this does not undo saved per-view scale
fits, provide world coordinates, or correct actual temporal model drift.

Quantization now retains constant-radius ties, rejects empty/invalid clouds,
requires finite positive reference and refuses silent integer saturation. Source
NPZ arrays are unchanged. UI notes distinguish self-consistency from correctness
and visible point estimates from unobserved surfaces. No metric-body claim.

Checks:19 scene3d CPU tests PASS (baseline16, three new targeted regressions and
extended sequence metadata assertions); synthetic20% radius change remains20%
under a fixed reference, constant-radius points survive, invalid references and
saturation reject, fixed color limits reveal changes. Node --check passed. Eight
local-viewer server tests also passed before starting the unchanged server.

New self-contained HTML has8frames/9views,9556131bytes, no external script loads;
all blocks share radius4.869417190551758 and reference938s; depth-color ranges
match the first frame per view. Pinned three.js/OrbitControls verified by builder.
New filename cancha3d-938-942.html denotes interval[938,942), with last sample941.5,
and is accepted by the existing viewer filename contract; earlier pages preserved.
HTTP200 from127.0.0.1:8871 matched the generated SHA256 and appeared in the match's
3D listing. Server remains loopback-only; no hosted page or Nexo publication.
Browser WebGL interaction was not tested: syntax/HTTP metadata is not a rendered
visual acceptance. The owner can now compare fixed/per-frame display locally.

Exact input/output hashes, requested times, proxy definitions, observed metrics
and local-delivery proof are in adjacent JSON. Exported times are legacy requested
seconds, not newly verified decoded PTS. No original media was changed; no remote
image/point-cloud upload occurred. Output is below the0.5GiB proposed bound.

URL: http://127.0.0.1:8871/media/scene3d/37434351/cancha3d-938-942.html.
Pending science: calibrated stationarity/ground masks, ray-domain fusion and
instance-aware depth/contact/body validation. Fable public-literature report is
independent of this private local code analysis; no external code review claimed.
