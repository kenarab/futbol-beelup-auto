# Native-depth archive measurement

Contract FE-003-native-depth-archive. Input is the successful maximum-quality
two-frame GPU pilot, source900.04/1500.0s. No new inference/GPU/quota changes.
Rust dense mode retains the existing overlap/edge/scale/median logic, native1024
ray grid, FP32 fused ranges and u8 view-contributor counts. Legacy modes retained.

Result: raw10485920B, gzip4577438B, byte-identical decompression verified. This
preserves the fused representation, not the nine original neural arrays/normals.
661946/662087 valid points,564667/564315 multi-view points. Calibrated circle
792323rays; uncovered rays stay invalid. First-frame overlap graph33edges;
frozen scale factors and per-frame residuals retained in the JSON evidence.
Approx4% cross-view log residual is consistency, not measured physical accuracy.
Visible boundaries between contributing views remain in depth maps; full temporal
and shadow/light quality is unvalidated. Do not promote this to a completed match.

Adapter initial final trial:5.1511s including input validation/pack/fusion/compress/
image export, peak RSS419246080B. Concurrent CPU verification made its timing
unsuitable as an isolated estimate. A follow-up measurement after those processes
ended produced identical raw/gzip bytes: fusion1.6651073s and gzip0.2274991s for
two frames, engine peak RSS341565440B. Host otherwise uncontrolled. Engine IO:
write_bytes10493952/syscw3 before IO-summary close; no per-row flush.
No neural execution repeated. Failed first summary-generation attempt retained;
fixed int-property access and reran only CPU work into a fresh directory.

From two frames at nominal25fps,900s means22500nominal frames: depth gzip51.496GB,
GPU inference16.697h, CPU fusion5.203h, gzip0.711h if serial. These omit production
decode/remap/transfer, orchestration, metadata and original/source video storage.
Actual native-frame count and production performance still need measurement.
Forecast is not a promise. Existing experiment disk had107922165760B available
at00:49ART; no space reserved for the full campaign by this feasibility check.

Useful full hashes/settings/geometry/projection evidence in adjacent
native-depth-archive.json and native-depth-isolated-timing.json. Raw experiment:
~/home.codex/experimentos/futbol-beelup-auto/native-depth-final-20261123/.
Source originals and diagnostic NPZ/PLY untouched. No bulk artifacts committed.

Checks: nine Rust unit tests passed. Two native-depth Python/integration tests
passed, including known-radius two-frame sphere with scale differences, PTS,
contributors, framing, corruption/trailing-data rejection. Four existing optical
sweep integration/route tests passed against the new engine, including legacy
video and points-only modes. GPU-free exact compression roundtrip passed on both
real frames. All temporary paths under~/home.codex/tmp. Coordinator review finds
this a feasible size representation, not acceptance of production3D geometry.
