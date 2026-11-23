# FE-007 — Orbitable illustrated consensus surfaces

Date: 2026-11-23. Status: implemented and technically checked; human acceptance pending.

## Authority and correction

The owner explicitly requests 3D camera control rather than another video and
rejects generic mannequin/stick-player replacements. Preserve the accepted
consensus sweep and illustrated appearance. FE-006 only delivered a video;
it did not satisfy this interaction requirement.

Owner feedback for the currently reviewed match: yellow-shirt player belongs
to Negro; another female player belongs to Negro but is not identified. Ten
active players, five per side, is a consistency check. It cannot create missing
players, establish identities, or force warm-up/sideline people into a team.

## Bounded implementation

Reuse the accepted 100-frame cache (source PTS 938.003–941.964), eight consensus
depth keys, lens and FE-006 protected color-only shadow correction. Export
connected observed surfaces from the existing Rust replay core, with source
UVs and a local illustrated appearance movie. Browser Three r128 renders the
actual exported mesh and permits orbit, pan, zoom, pause and time selection.
Do not reuse the rejected schematic player meshes or their team assignments.

This is four seconds before reported kickoff, not a 900-second reconstruction.
Neural depth, its interpolation and missing surfaces remain estimates. No new
model inference, GPU queue request, hidden backs or metric-scale claim.

## Acceptance and checks

- Actual nonplanar indexed triangles, not a video plane or point sprites.
- Mouse movement changes the 3D camera independently of playback.
- All 100 frames retain source timestamps, observed geometry and current RGB;
  time changes preserve the chosen camera. Illustrated texture and protected
  shadow correction remain, without generic body replacement.
- Explicit owner team observations retained separately from unknown tracks;
  10/5/5 check reports unvalidated coverage, not fabricated assignments.
- Flat authenticated Nexo bundle, pinned local JS, <=32 binary chunks and
  <=8 MiB/file; no remote runtime dependencies. Target <200 MB for this slice,
  <=2 geometry chunks resident. Original input remains unchanged.
- Rust unit tests cover depth-boundary/invalid-face rejection and packing;
  offline package validation checks every frame, finite positions, indices,
  times and hashes. Chromium verifies real mesh, orbit/pan/zoom, temporal
  updates and camera retention; capture and inspect a screenshot.
- Buffered experiment outputs, final /proc/self/io, elapsed time and size.
  Human visual acceptance and complete-match reconstruction remain pending.

Self-review: reuse the existing reconstruction rather than substituting avatars;
the exported mesh has holes and inferred depth. No new reviewer agents launched.

Results:25Rust tests,3adapter tests and real Chromium mesh/orbit/pan/zoom/playback/
seek checks passed.128150613B curated diagnostic package; this repeated full-mesh
format is not the final900s/1GB actor-and-photo-background representation.
Evidence: [audit](../audits/2026-11-23-interactive-consensus.md).
