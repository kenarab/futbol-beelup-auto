# Shadow baseline: partial, not accepted for production

Contract: FE-003-shadow-fixtures, owner request2026-11-22. CPU OpenCV MOG2 uses six
original fixed-camera frames; held out requested1500/1770s, actual1500/1770.037s.
Analyst body/ball rectangles are provisional protection, not owner ground truth.
Rust CLI applies ground/color/protection gates and composites with median background.
No CUDA, new weights, GPU-profile mutation, or modification of original media.

Final artifacts remain local on the experiment disk:
~/home.codex/experimentos/futbol-beelup-auto/shadow-fixtures-final-20261122/.
index.html compares original/candidate/mask. Lossless PNG/packed blocks accompany
JPEG viewing exports. Useful summary, hashes/settings/annotations and PTS are in
the adjacent shadow-fixtures.json; no media committed or portal publication claimed.

Measured wall1.0182204s, peak RSS419246080B. Model/settings/version/code/binary/input
hashes recorded. Accepted candidate pixels983/1907, rejected candidate pixels
63988/85076. Protected pixels changed0 in both frames, checked against original
lossless RGB. This follows from the supplied protected rectangles and does not
prove complete body/ball detection. Visual inspection of1500mask: some isolated
ground shadows removed; important nearby cast shadows remain inside rectangles.
Recall is not measured. Confirmation of light origins, held-out geometric residuals
and all-position/temporal removal remain unresolved. Do not promote to900s input.

IO pilot found OpenCV direct imwrite generated824syscw in1.0731s/26.43MB. Replacing
it with imencode into memory plus8MiB buffered file writes reduced measured syscw
to17 in1.0182s with the same accepted masks and26.43MB write_bytes. This reduces
system calls, not bytes. The short bounded process closes files at exit; this is
not evidence of a sustained<1write/s campaign. Few packed blocks, no per-row flush.

Checks: rustc --edition2021 --test experiments/ray_sweep_engine.rs, nine tests
passed, including dark-kit/ball protection, dimmed-ground exclusion, existing
ray/scale/ownership/replay checks. Optimized engine compiled. Adapter executed
on the exact eight prepared fixtures, validated source hashes/output framing/PTS/
protected-pixel preservation. Three bounded CPU trials used fresh output paths;
later two justified metadata and disk-write changes. GPU pilot had already ended
before these trials. All used authorized TMP/cache paths and CUDA_VISIBLE_DEVICES=''.

Review: coordinator inspection against acceptance marks the implementation usable
as a bounded baseline, experiment inconclusive for production; no independent AI
reviewer launched. Next work needs tighter body masks and measured light/shadow
directions, without erasing dark kits or claiming a unique stadium light.
