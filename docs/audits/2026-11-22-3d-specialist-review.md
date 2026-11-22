# Specialist review disposition — 2026-11-22

User explicitly authorized Fable specialist launch, enough papers to resolve
questions, and local12GiB GPU/small AI consideration. Role defined as camera
geometry and3D reconstruction specialist. Current input revision2a8920b; dirty
unrelated calibration/viewer files preserved. Daily git fetch origin exited0
on22November; no pull/merge/reset. Fetch timestamp in adjacent evidence below.

Permission review rejected an initial private-source payload before execution.
No private repo text, images or result metadata was sent to the successful public
paper-research invocation. That prompt contained only general camera/body/fusion
questions and public hardware/operation constraints. No tool bypass or indirect
private-data route. CLI tools allowed WebSearch/WebFetch only, no shell/Read/Write,
MCP/plugins/customization/session persistence. Included-plan profile, API/provider
environment keys removed; no purchased/reset credit or paid API key used.

Main requested response: claude-fable-5-2. CLI modelUsage also reports
claude-haiku-5-5; summary does not attribute calls, so do not claim Fable was the
only model used or invent the auxiliary purpose. One actual invocation325.324s,
exit0,50turns, no permission denials. Web-native API counters in the summary are
not a retained per-tool trace; [V]/[M] source-access labels belong to the report.
The coordinator independently checked the core primary pages listed in JSON.
No code review by that external specialist is claimed after the privacy change.

Accepted decisions: reuse existing arrays before new inference; preserve a fixed
camera/world frame and temporal display reference; do not merge same-center
views as triangulation evidence; distinguish radial distance from crop z;
retain moving/turning body-relative views while modeling articulation; evaluate
one radial estimate per ray and person-instance ownership before new models.
The immediate CPU patch only exposes temporal normalization; it does not
implement global ray-domain optimization or recover metric body shape.

Candidate next model: UniK3D-S for direct fisheye rays. Primary paper describes
universal-camera spherical3D; repo accepts known camera/ray conditioning in eval.
License/hardware needs are tracked separately, not assumed approved. GVHMR is a
body-motion candidate, not implemented and not a validated sports pipeline here.
VLM responses must be evaluated on known injected defects, not accepted as numeric
geometry. Installed qwen3.5:9b/gemma4:12b declared vision capabilities via local
metadata calls only; neither was loaded/invoked. Their disk sizes do not prove
admission under Nexo's current shared policy.

Not adopted:20–50frame suggestion exceeds this slice's existing8frame window;
use those8 first. No automatic scale+shift transform is justified for every
model output: verify its convention before choosing the solver. A known plane
requires checked calibration/measurements; current by-eye dimensions are not
surveyed truth. Ground contact fails during jumps/slides or hidden feet. Fable
memory-cited statements, unverified licences, large-body assets and zero-baseline
multi-view-network behavior remain research gaps, not acceptance evidence.

No new neural inference, weights, installation, GPU use, service restart or
hosted artifacts. Actual code/CPU diagnostics are reviewed locally by the
coordinator and documented in the separate temporal display audit.

Coordinator follow-up resolves one report gap by source inspection only:
UniK3D revision29f7862f3c3ee79c53ef0153dfc901ce511df575 infer outputs include
`distance=norm(points)` and `depth=points[:,-1:]`, so use distance for spherical
range and depth for crop-camera z. Normalized rays are a separate output. The API
accepts explicit rays; its eval mode is required to condition on known camera
geometry. Verify ray resizing/padding and pixel convention with CPU fixtures
before use, not by copying unrelated camera parameters. Source/model metadata
is pinned in docs/research/unik3d-source-2026-11-22.json. Small safetensors file
141789264B is public/ungated; model card has no separate licence tag, repository
software CC BY-NC4.0. No weight download or runtime-compatibility measurement.
