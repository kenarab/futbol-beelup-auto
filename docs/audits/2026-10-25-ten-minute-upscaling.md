# Ten-minute render preflight — 2026-10-25

Authority U12; bounded spec prepared before execution. Earliest complete match:
35379808, 2026-09-14. Requested nominal clock interval20:20–20:30. The first
original starts20:05 although the page labels20:00. Exact URL START-label parsing
maps original003.mp4 to combined-media offset900.48s. Container
padding makes clock labels approximate; the requested output is600 media seconds.
The two offline clock regression tests pass, including the dangerous case where
one original's END label equals the next one's START label. An initial hardware
codec probe used600.32s before this distinction was corrected; it proves codec
capability, not the requested render interval. The actual model benchmark and
render configuration use900.48s.

Preserved source SHA-256: `294f0c996c916818c66a33a931960ab169a029d6b4d7d726fee57be6190cc27d`.
Selected x2plus SHA-256: `49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb`.
Executed worker SHA-256: `bfa193519cb01ee37dd5c20680b86eac39239f3ce9fe554e9c390e14a5538fe2`.
Executed spec SHA-256: `97b8bef085e4bace027992bb0765ba43f6cdd903e92f34c09f180b885a0c6255`.
Exact files and metadata are preserved under
`<data>/outputs/ten-minute-upscale-20261025-35379808/`.

Actual NVDEC CUDA-frame download→CPU v360→NVENC H.264 probe passed. The separate
full-size2048×1152 NVENC probe/decode passed. FFmpeg8.0.1 has no GPU v360 filter;
geometry and host/color transfer remain CPU work. No GPU projection is claimed.

Initial1.4GiB RAM admission was rejected before inference, with completed-run
cache still charged to the project. No limits or caches were changed. An admitted
CPU-only model load measured779,380KiB peak RSS with CUDA uninitialized. Revised
host estimate0.95GiB adds about0.2GiB above that load peak, before the launcher's
30% margin and additional hard-bound allowance. The three-frame GPU benchmark
was then admitted and completed without OOM, fallback or retries. Its cgroup
bounds are distinct from CUDA allocator figures and total-device VRAM.

Native full-frame x2plus FP16, batch1, CUDA0; different from the earlier tile
configuration. Actual frame processing seconds: 0.7946, 0.5417, 0.5318.
Warm mean0.5367s/frame; rough15000-frame inference
extrapolation2.24hours, excluding final
mux/decode and not a completion deadline. Peak CUDA allocated
1,248,670,720bytes; reserved1,824,522,240bytes.

The representative target frame was inspected: both goals and players are
visible, with provisional wide geometry and black boundary areas. This establishes
neither perfect calibration nor improved detection or identity. The owner's
20:10–20:15 start-of-play hint is not a verified kickoff. No kickoff/event model
ran as part of this render preflight.

Long-render activation and observed progress are recorded separately below.
Transient codec logs and launch evidence remain under
`~/home.codex/tmp/ten-minute-upscale-20261025/`. Models, footage and outputs are
outside Git. Final frame-count/audio/decode verification remains pending until
the long worker completes; a successful preflight alone is not final acceptance.

## Long run activated

Committed worker revision6ff0ee1 launched as the independent user service
`futbol-upscale-35379808-20261025.service`, invocation
2a37f2a044d8495f8e6bfcd4c2c71035. The existing memory launcher admitted the
0.95GiB estimate without changing project/pool limits. Actual progress observed:
400 frames, 16.00 seconds of600 processed, status running.
A device sample observed100% GPU utilization and2321MiB in use; this is a sample,
not a peak-VRAM benchmark. Python peak RSS at the first75-frame observation was
1,302,108KiB, above the initial estimate and close to the launcher High after
margin; hard/project bounds remain unchanged and can throttle/terminate work.
No OOM was observed at that check. This does not prove long-run stability.

Every25 frames progress.json records measured rate and provisional remaining
time; every250 frames a ten-second chunk is finalized. Full launch argv/env are
in task long-launch.json, logs in long-run.log. The job remains incomplete until
the worker's final mux/probe/decode/hash checks succeed. No other GPU inference
is launched while it owns the GPU lock. No automatic retry or full-match run.

The first finalized250-frame/ten-second chunk also passed complete CPU FFmpeg
decode. This validates that actual chunk, not the unfinished600-second export.
Nexo ingested the running milestone. The bounded CPU completion reporter is
active in Nexo's transport scope and will publish at most one terminal result;
see docs/nexo-reporting/ACTIVATION.md. Owner visual acceptance remains pending.
