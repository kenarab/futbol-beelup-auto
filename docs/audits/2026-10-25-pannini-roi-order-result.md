# Pannini central x2plus GPU pilot result

Requirement U19/U20; spec docs/specs/pannini-roi-upscale-order.md. Frozen input
revision b55e7c187ca3d36f1099209bcecca122f2ee51d9, tracked-clean, preserved until
queue terminal. No alternate checkout, hidden changes, direct CUDA launch or
retry. Nexo registered profile in5ec879f; exact fingerprint and queue timestamps
are recorded in adjacent JSON, with immutable run.json SHA256 and report hash.

One official submit: ops/gpu-dispatcher.py submit --project futbol-beelup-auto
--profile futbol-pannini-roi-order-v1 --request-id pannini-roi-order-20261025-v1.
Official status completed, exit0. Queue wait5.482s, admission-to-terminal22.921s,
worker15.949s. The prepared CPU environment check passed before submission;
three geometry/global-tile/cancellation tests from preparation are reused without
rerunning unchanged implementation. Actual run validates locked CUDA stack on
NVIDIA GeForce RTX3060, native2x FP16 x2plus and FP32 bicubic CUDA projection.
CPU builds maps, reads/writes PNG and assembles tile outputs.

Three input frames actual PTS900.48/1200.64/1470.647s, output1280x720 each.
Mean pipeline seconds: full projection/SR/crop1.5986545; ROI projection/SR
0.6266980; raw-source SR then projection0.3889813. A/B use15/6 network tiles;
C uses6. All decoded A/B pixels and PNG hashes are identical for all three
frames (max absolute difference0, MAE0, equal fraction1). C changes edge/texture
appearance. Method time includes geometry/inference/transfers/stitch, excludes
PNG writes. Total includes imports/preflight/model loading and image writes.
Model load0.4751s. CUDA allocator peaks allocated244577280B/reserved589299712B;
process peak RSS1361076KiB. Allocator counters exclude other CUDA context/driver
memory; these are observed values, not universal runtime guarantees.

Recommendation: keep ROI Pannini before x2plus as next candidate: same output as
full panorama at about2.55x lower mean pipeline time in this still pilot. C is
faster but visually different and remains a candidate for later temporal/owner
validation. First A can include kernel warmup; three stills do not establish
video throughput, flicker, true recovered detail, tracking, goals or player ID.
Lens f363/center512 remains provisional, ROI fixed (not ball-following).

Independent content review: Codex gpt-6-astra found no blockers. Verified15
worker output hashes and15 published copies against run.json;19 new assets
regular and under8MiB; timing/recommendation/limitations faithful. Report template
is committed separately from external images; original media/weights untouched.
Publication uses existing Nexo group, keeping seven preparation files and all
previous links. Visual acceptance by the owner remains pending.

Publication activated 2026-10-25T22:19:00-0300, Nexo commit55da647. Distinct Codex
gpt-6-astra registry review found no blockers: only own group changed, seven
previous files retained and nineteen added, pending visual approval. One
coordinated project-files.service restart; HTTPS checks with pinned certificate
confirmed root/overview/catalog200 and all26 file hashes200, anonymous401,
unregistered404 and existing artifact200. Exact transport proof is embedded in
adjacent JSON. No transport code or dispatcher reload. Live report:
https://192.168.1.99:8870/media/futbol-pannini-roi-order/results.html.
