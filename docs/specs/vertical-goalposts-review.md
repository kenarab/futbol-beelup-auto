# Vertical goalposts after fisheye reconstruction

Status: partial geometry result; delivery validated,2026-10-25. Owner: @agente_coordinador.
Authority U17: owner finds current reconstruction fairly good and requests an
additional perspective adjustment so goalposts are at least approximately vertical.
This is provisional geometry feedback, not approval for the GPU comparison.

Bounded CPU-only experiment: reuse source35379808 at900.48s and the fixed-center
363px equidistant hypothesis. Inspect actual posts at both goals, record endpoint
associations and estimate their common vertical direction. Distinguish lens
straightening from perspective/virtual-camera orientation; rotation alone need
not make separated converging verticals parallel. Use a level virtual camera and
off-axis framing, or an equivalent documented projective transform, to align
measured posts vertically while preserving field context. Render at most six
candidate stills, wide/local only; preserve all registered media. No upscaling,
GPU task, model download or full video export. No claims of physical calibration.

Acceptance: before/after same-frame report including source, wide/local views,
post association overlay and measured angular/straightness residuals. Goalposts
visible at both goals in the wide frame; quantify lost field/context and black
regions. Fit residuals are not independent validation. Use held-out posts when
visible and report unresolved distortion. Owner visual review still required.
Publish a new versioned report in Nexo under Fútbol, retaining old report links.

Verification: meaningful synthetic perspective/gravity regression, finite output
and exact source/map metadata; visual inspection of candidate and overlay;
scoped tests/whitespace; distinct read-only review of registry and claims before
viewer reload; authenticated TLS report/image hashes and overview link.

Sources: U17 owner message2026-10-25; previous fit/view-pair metadata and audit
are implementation evidence. FFmpeg v360 documentation and source, retrieved
2026-10-25, https://ffmpeg.org/ffmpeg-filters.html#v360 and
https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_v360.c describe
flat/fisheye projection and yaw/pitch/roll. Coordinate alignment and off-axis
framing are local geometric design decisions, not an external standard.

Pilot disposition: the first three renders used an unsuitable default heading
that clipped a goal; they are rejected diagnostic previews. Final framing uses
the horizontal angular bisector of measured goal directions. Refine the gravity
fit by endpoint tilt on three posts, keeping the fourth out of the vertical fit.
This is a local objective change within the still-frame pilot, not a lens refit.

Result: residual tilt remains1.28/3.24/7.17/8.75degrees; both goals preserved.
Near touchline lost from wide framing; black-pixel fractions and context changes
recorded in the audit. Curvature between endpoints was not quantified. Thus
geometry acceptance is incomplete, even though publication and synthetic tests
passed. No new GPU inference or video run is authorized by transport validation.
