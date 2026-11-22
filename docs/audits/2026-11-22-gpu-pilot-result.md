# First admitted GPU3D pilot: stopped on RAM

Nexo request key: futbol-beelup-auto:moge-max-two-frames-20261122-v2.
Profile: futbol-moge-max-pilot-20261122. Checkout commit
cc293d5c8a24b2505c9168857083617533b542a7; contract SHA256
8e7b5c711e507aa5e72ed277ee3afa46d3f29c02c4229c27c44cf93f4275cdf9.
Original result: ~/home.codex/experimentos/futbol-beelup-auto/
gpu-moge-37434351-20261122/pilot-run-01/pilot-metrics.json.
Useful original metrics are preserved in the adjacent gpu-pilot-result.json.

Measured result: failed exit1, one consumed attempt, no completed views or frames.
Queue start1795389922.6906238/end1795389940.1320448, elapsed17.4414s.
Process11.2284313s, monitored work3.4832938s. Same ViT-L checkpoint loaded on the
RTX3060 in1.1789412s. The monitor stopped work on RSS exceeding1.4GiB. Sampled
RSS1762091008B; RUSAGE peak1805705216B(1.6817GiB). This is not a demonstrated GPU
OOM. Observed process VRAM max2742MiB; Torch allocated peak2650735616B, reserved
peak2728394752B. No per-view inference latency or production forecast is available.

Whole-board energy sampled0.0340074Wh includes unrelated board activity, excludes
CPU/system, and is neither marginal model energy nor monetary cost. Original IO
write_bytes28672/syscw62 includes startup/runtime output. No3D artifact was produced.
No automatic retry or budget reset. Nexo evidence commit928d60b records its receipt.

Next proposal, not executed: same frozen code/runtime/model/inputs/settings,
RAM2.25GiB estimated, outputpilot-run-02,600s, one new attempt. Nexo admission
uses RAM*1.3 plus existing usage against MemoryHigh. Proposed temporaryHigh3.25GiB,
Max4GiB/Swap1GiB unchanged, leaves about256.6MiB with the prior usage reading;
it does not guarantee future admission or model completion. RestoreHigh2GiB after
terminal job/empty slice/MemoryCurrent<2GiB and verify kernel, without cache drops.

Proposed contract b14b485a804fcb111cee3f48d360569fc78ff2cc5005affd0ecabf7e65009fb8;
proposal f2ec53bac9d031a5f4b743c4bc091478ba8edd45d24fd6f46980562cfa54feef at
~/home.codex/tmp/gpu-scene3d-20261122/profile-proposal-v3-pending.json. Nexo reviewed
the exact proposed package and memory-policy schema at20:30ART. Owner permission
requested through UI at20:30ART; no answer received when this record was written.
Do not register/apply/submit while PENDING. No code or original failed profile
mutation is needed. Source900..1800/full900s and shadow/light validation remain
unfulfilled. No GPU-derived visual quality claim or full-match conversion claimed.
