# Dewarped x2plus comparison — 2026-10-25

Authority U11; spec prepared before implementation. Source match36058628,
recording interval [1800,1802), SHA-256
`b1995b9c03e7924b0d678469b4ee1257ea0b024b4b1705dc02e7c5efadaa6418`, unchanged
after processing. CFR normalization produced 49 frames/1.96 seconds at 25 FPS;
original PTS/time base and normalization are recorded separately in run.json.

Five CPU projection previews were inspected. Selected existing approximate CLI
settings, not recovered prior tuning: rotation−15°, input FOV180°, yaw0°,
pitch25°. Wide cylindrical view: FOV170°/100°, 1024×576 before 2×. Fixed local
perspective: FOV90°/58.7155°, 640×360 before 2×. The local view contains central
players and omits some context; it is not automatic ball following. Both goals
remain in the inspected wide frame. Residual geometry and temporal quality
still need owner review; an approximate cylindrical view is not full calibration.

Native x2plus weights are unchanged from UP-001, SHA-256
`49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb`.
The single CUDA0 worker reused tested tiling (256 core,32 context), FP16/batch1,
with a shared GPU lock,600-second inference/900-second outer bounds. It was
admitted through Nexo's existing wrapper at1.2GiB estimated host RAM, with its
existing margin/limits. No limit was increased or cache forcibly dropped.

| Variant | Frames | Variant wall seconds | Processing seconds | Peak CUDA allocated bytes |
| --- | ---: | ---: | ---: | ---: |
| Wide Lanczos | 49 | 2.94 | 0.629 | n/a |
| Wide x2plus | 49 | 46.73 | 44.510 | 244,577,280 |
| Local Lanczos | 49 | 1.11 | 0.226 | n/a |
| Local x2plus | 49 | 18.07 | 17.119 | 224,531,456 |

Whole worker79.07 seconds; CPU dewarp0.918 seconds wide/0.645 local. Both neural
runs reserved572,522,496 CUDA allocator bytes; this is not total-device VRAM.
Output sizes2048×1152 and1280×720. Input hashes match within each geometry pair;
all four audio payload hashes match the original pilot's common encoded audio.
Every export passed frame/shape/duration checks and complete short video/audio
decode. Color/encoding policy matches UP-001. No detection or identity gain was
measured, and differing wide/local projections are not a model-accuracy benchmark.

Executed worker SHA-256:
`66dbc1a8a7a2ae333bd422028a9ae49cda56932a27d6e7ab3faf87b612cd3d14`.
Executed ready-spec SHA-256:
`5a3c0e7a2488b7d631d6c45551c0ff751e1e6d7fea43980c2f12bf111492b3a7`.
Both exact files are preserved beside run.json and previews/help provenance in
`<data>/outputs/dewarp-upscale-pilot-20261025-36058628/`.
Transient launch/logs are under `~/home.codex/tmp/dewarp-upscale-20261025/`.
The two existing meaningful tiling tests passed; worker syntax and staged
whitespace were checked. No full-match or extra detector run occurred.

Published via Nexo commit4f7aa21 after its15 media/browser tests passed and a
distinct read-only gpt-6-astra review verified the six registered files. Only
project-files.service reloaded. Actual authenticated HTTPS verifies all six
hashes, four MP4 ranges/HEAD, root card,401 without credentials and404 for unknown
files. Details: task published-verification.json. No server code/limits changed.

URL: https://192.168.1.99:8870/media/futbol-fisheye-upscaling/comparison.html
Owner playback/quality acceptance remains pending. The owner nevertheless
explicitly selected x2plus and subsequently authorized the separate ten-minute
benchmark; that request does not retroactively establish visual acceptance.
