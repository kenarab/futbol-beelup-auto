# FE-007 — Actual orbitable illustrated consensus

Date2026-11-23. Coordinator self-review; no new reviewer agents or inference.
Source baseline: main feced56 plus this scoped change. Owner acceptance pending.

## What changed

FE-006 only published a video. This correction exposes the same estimated
observed surfaces as an indexed Three mesh, with current-frame illustrated
source texture. It does not substitute the rejected generic player bodies.
Rust reuses the existing replay depth recovery/interpolation, source rays and
protected color-only shadow correction. A256-square subsample of those rays
forms connected triangles; invalid ranges/depth jumps above1.15 are not joined.
Geometry and texture have100 frames, source938.003..941.964, not900seconds.

Owner observations now distinguish confirmed yellow-to-Negro from tentative
green-to-Negro. Another woman belongs to Negro but has no verified track or
identity. Ten active players/five per team is retained as a consistency rule.
No automatic identity/team assignment is claimed; the rejected tracks cannot
be made reliable just by forcing their counts to five.

## Execution and verification

All command temporaries use home.codex/tmp; outputs use the experiment disk.
Cached input SHA296829396f76cbbfe23511c2d960f876cc67cae054c8a7eddbf2d7c7826ba686
and FE-006 cleanup-run-03/shadow-input.bin were reused without new CUDA.

Commands (TMPDIR/TMP/TEMP set to home.codex/tmp):

```
rustc --edition=2021 -O experiments/ray_sweep_engine.rs -o $TMPDIR/consensus-mesh-20261123/engine
rustc --edition=2021 --test experiments/ray_sweep_engine.rs -o $TMPDIR/consensus-mesh-20261123/tests
$TMPDIR/consensus-mesh-20261123/tests
# engine --replay-mesh CACHE SHADOW_AUX NEW_EXPERIMENT_RUN
# .venv/bin/python experiments/consensus_mesh_page.py --source RUN --vendor PINNED_VENDOR --output NEW_RELEASE
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=experiments .venv/bin/python -m unittest experiments/test_consensus_mesh_page.py -v
node --check experiments/consensus_mesh_viewer.js
node --check experiments/check_consensus_viewer.mjs
# node experiments/check_consensus_viewer.mjs PINNED_CHROME LOOPBACK_RANGE_URL NEW_TMP_PROFILE mesh
git diff --check
```

25 Rust tests,3 adapter rejection tests and both syntax checks passed. All25
chunks/100frames passed finite-coordinate, count/index/length/time validation.
Covariance eigenvalues0.0679/0.5779/0.6633 confirm exported geometry is not planar;
this is not an accuracy measurement. Appearance video: H264512x512,100frames,
4.000seconds, full FFmpeg decode exit0. Protected RGB changes and all source
geometry-range changes remain zero under the provided masks.

Chromium checks: indexed Mesh65536vertices/~80000triangles, orbit/pan/wheel,
seek25/50/75/99 with changing geometry/PTS, retained camera, synchronized
appearance playback, wireframe inspection, one GPU geometry and <=2 decoded
chunks, no JS exceptions. Screenshots inspected at normal/lateral camera:
illustrated surfaces retained; holes, stretched outlines and incomplete body
depth remain. First browser attempt failed video seek on SimpleHTTP without
ranges; unchanged bundle passed using the manifest-scoped range preview.

## Cost and limits

Export3.012s; packaging16.602s. Bundle128150613bytes/30files,25binary chunks
each<8MiB,3pinnedlocalJS,one4sappearanceMP4 andHTML. Buffers are reused on GPU;
only current/next decoded chunks are retained. This diagnostic repeats full
surface geometry and is **not** the final storage design for900seconds or an
assertion that the complete match meets the owner's1GB target. Static-photo
background plus compact player/ball/goal geometry remains pending.

Engine /proc/self/io:45write calls,231714816physical bytes, no explicit fsync;
chunk boundaries account for the write frequency (~15calls/s over this short
3second export), above the1/s target. Buffering does not reduce geometry bytes.
The231MB private stage also contains raw appearance and shadow masks; only the
128MB curated viewer is submitted for publication. No original was changed.

Depth is inferred/interpolated, scale relative, unseen backs absent. The clip
precedes reported kickoff and cannot establish valid5v5 active-play coverage.
Shadows remain partly visible and person masks are not whole-body ground truth.
No score, ball trajectory, formation prediction or reliable identity claim.
Full900s consensus3D, compressed actor/background representation and verified
team interpretation remain outstanding. Nexo publication evidence is separate.

## Published delivery

Nexo reports publication17:23ART at
https://192.168.1.99:8870/media/futbol-consensus-mesh-20261123/index.html,
grouped under Fútbol in /reports. Manifest SHA256
24d83d2e17bf09802fa7aa11dbc74cad9de0b88801383dd17a88ab7667991030
and Chrome evidence e4bc72b69fff2bff07d9d5ca1d24074f3c894a0a6b8dce3400d8da8c2bfe4a48
match the frozen release. Nexo verified30HTTPS200/hash/MIME responses,401 for
anonymous access, exact3JS/25binary CSP,MP4/binary206ranges,404for unregistered
resources and405POST. Previous FE-006 static group remains unchanged. Evidence
in Nexo: evidence/futbol-consensus-mesh-publication-20261123.json.
Only portal reload; no new inference or quota change. Local Chromium playback
is distinct from delivery checks; HTTPS playback/human acceptance not asserted.
