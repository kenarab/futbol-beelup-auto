# Fixed-camera cast-shadow fixtures

Authority: owner2026-11-22 requests distinguish cast shadows from players, infer
fixed light origins from several images and remove shadows across court positions.
This slice prepares bounded evidence before applying any masks to the15min archive.
Parent requirement: FE-003-gpu-2015-2030. No additional model download or CUDA job.

Inputs: eight already decoded original fisheye frames of37434351 at requested
900,1080,1200,1380,1500,1620,1740,1770seconds, actual PTS/hashes in source-frames.json.
Use six background/calibration frames; hold out requested1500/1770 for evaluation.
Camera calibration is the existing approximate metric fit, not surveyed geometry.
Preserve immutable original RGB. Do not use an upscaled/artificially drawn image
as an observation. Visible stadium floodlights indicate multiple light candidates;
neither a unique light nor accurate physical height is established by appearance.

First candidate: OpenCV MOG2 background/shadow classification, median empty-ground
reference and protected body/ball regions. MOG2 shadow label127 is a hypothesis,
not sufficient evidence: dark kits may also resemble dimmed grass. Restrict removal
to verified pitch ground outside protected objects; ambiguous pixels stay original.
For a few frames, record explicit analyst annotations with provenance/uncertainty,
including dark shirts, legs/feet, bright ball, shadow-only regions and lamp pixels.
Do not describe analyst annotations as owner-validated labels or measured accuracy.

New project lighting-fit/acceptance logic belongs in a Rust CLI extending the
existing ray engine; Python remains the codec/OpenCV adapter. Reuse existing
fisheye camera/ground primitives rather than maintaining a second projection model.
Pinned OpenCV native MOG2 is reused, not reimplemented. No extra service/component.

Fit one/multiple fixed-light hypotheses only where foot/shadow ground observations
support them. Report geometric residuals and held-out direction errors separately
from color-mask checks. Known lamp image rays constrain origin direction but do
not independently determine depth/height. Multiple shadows/occlusions may remain
unresolved. Do not apply a global removal mask while held-out bodies/ball are lost.

Acceptance: original/mask/cleaned comparisons with exact PTS, protected-body/ball
pixel preservation, explicit ambiguous/shadow-only regions, held-out residuals,
model/settings/code/inputs hashes, runtime/RSS/write_bytes/syscw and limitations.
Human acceptance of the side-by-side report remains pending. A color filter alone
does not satisfy confirmation of light origins or temporal3D reconstruction.

Limits: CPU-only preparation after GPU benchmark or recorded concurrency,8frames,
<=300s,<=1GiB working RAM excluding existing model adapters, <=100MiB outputs,
buffered files on ~/home.codex/experimentos/futbol-beelup-auto/. Preserve useful
summary in repo. No full-frame per-row writes; no automatic production promotion.

External source retrieved2026-11-22:
https://docs.opencv.org/4.13.0/d7/d7b/classcv_1_1BackgroundSubtractorMOG2.html
getDetectShadows/getShadowThreshold/getShadowValue/apply: dimmed-background rule,
default shadow label127 and frozen learningRate0. 4.x redirected to4.13.0;
installed4.14.0 must be checked locally; compatibility otherwise unverified.
Thresholds/protection/light assumptions are local experimental decisions.
