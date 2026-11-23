# Native-ray archive feasibility, CPU-only

Owner asks15min3D/max quality, measured cost, destination size and local portal
delivery. Parent: FE-003-gpu-2015-2030. Successful second pilot has two frames,
18views1024x768, FP32 geometry. Prototype NPZ per frame~158MB cannot scale directly.

This bounded slice reuses those exact outputs; no neural inference or GPU submit.
Extend the existing Rust consensus engine with a separate versioned dense-depth
mode. Preserve legacy FSWEEP01 behavior. New FSWEEP02 requires exactly2frames,
9views,1024x768,1024square original-fisheye ray grid. Reuse calibrated lens,
overlap-graph scale alignment, edge rejection and median consensus. Native grid
is a local representation decision, not extra observed detail or new viewpoints.

Output FSDEP001: little-endian count:u32,grid:u32,lens6:f64,basis9:f64,reference:f64;
each frame PTS:f64,grid² radial ranges:f32,grid² contributor counts:u8. Rays and
original source RGB recover visible point geometry/color. Invalid ranges are NaN.
Lossless gzip wraps this representation; no f16/quantization or spatial/temporal
subsampling. It preserves the chosen fused depth, not every original neural
prediction/normal/per-view texture. Source media/PTS/calibration remain essential.

Limits: two pilot frames,CPU<=300s,working RAM<=1GiB,raw/interchange<=200MiB,
experiment disk with10GiB safety margin, buffered writes at close/every3s.
Python adapter reads NPZ/codecs and verifies exact compression roundtrip; Rust
owns geometry/fusion. Preserve originals. No campaign/extra GPU or quota change.

Acceptance: legacy Rust checks pass, dense protocol synthetic fixture preserves
known radius/counts/PTS and rejects wrong shape/trailing input; real two-frame
output has valid nonnegative depth/mask/count consistency, gzip byte roundtrip,
measured size/time/RSS/IO and code/input hashes. Nominal25fps15min forecast clearly
extrapolated from2frames. Frozen scale graph/mask failures and unverified temporal
geometry/light/shadow accuracy remain limitations. Do not claim full900s complete.

Publish only a static bounded report with source/depth sample images and timing/
storage table through Nexo under Fútbol. Raw diagnostic NPZ/PLY stay local. No CDN,
scripts or confidential files. Human3D/video acceptance remains pending.
