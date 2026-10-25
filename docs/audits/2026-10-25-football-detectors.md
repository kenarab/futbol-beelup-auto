# First local football detector baseline — 2026-10-25

Authority: U9, `docs/specs/football-event-pilot.md`. Owner authorized the inventoried
weight downloads and trials after upscaling delivery. The LAN comparison was
published/HTTP-verified first; the owner later clarified that visual validation
is still pending. No further inference is being expanded ahead of that review.

## Downloads and execution

Downloaded three linked Roboflow checkpoints and SigLIP safetensors/configs to
`/home/alephbet/home.codex/data/futbol-data/models/football/`.
Total: 1,226,473,934 bytes including the 800 bytes of SigLIP JSON configuration.
`sources.json` records URLs, bytes and SHA-256. SigLIP's publisher digest matched;
the Drive checkpoint hashes establish local identity, without publisher digests.
No dataset or duplicate PyTorch SigLIP checkpoint was downloaded. No training ran.

Repository base: `b99d50f`. Executed worker SHA-256:
`4d9affffdf4d9ac7cb25b8713b1d475d59c5934829413a500497d5c92064245c`.

One serialized CUDA0 worker ran player then ball detection on match36058628,
source recording interval [1800,1810), normalized to 8FPS, 80 sampled frames/model.
Source hash remained `b1995b9c03e7924b0d678469b4ee1257ea0b024b4b1705dc02e7c5efadaa6418`.
The worker uses explicit local files, batch1, imgsz1280, confidence0.25 and FP16;
Ultralytics8.4.159 warns that its accepted half argument is deprecated. No fallback
or auto-install/model download was enabled. Object class names and checkpoint
epoch/image-size metadata are retained in detections.json.

Launch from Nexo used its existing quota wrapper:

```text
.runtime/langgraph-env/bin/python -B -m nexo.memory_quota run
--project futbol-beelup-auto --ram-gib 1.4 --
timeout --signal=TERM --kill-after=10s 900s
<futbol>/.venv/bin/python -B -u <futbol>/experiments/football_detection_pilot.py
--source <data>/matches/36058628/match.mp4 --weights <data>/models/football
--output <data>/outputs/football-detection-pilot-20261025
--scratch <temporary>/football-pilot-20261025
```

Full argv/env/log retained in the task evidence. This uses the registered
futbol slice, existing parent admission and kernel memory limits; no limits were
raised or caches forcibly dropped. The wrapper added 30% estimate margin and its
existing bound. The observed project slice MemoryPeak was 1,956,405,248 bytes;
this includes cgroup memory/cache, not just Python RSS or VRAM.

| Detector | Wall seconds | Frames with any detection | CUDA peak allocated bytes |
| --- | ---: | ---: | ---: |
| Player | 10.82 | 80/80 | 425,007,616 |
| Ball | 8.89 | 80/80 | 383,755,264 |

Whole worker: 24.07 s, exit 0. Both clips passed full FFmpeg video/audio decode.
The decoded input hashes matched across runs; outputs contain 80 frames at 8 FPS,
1024×1024. JSON keeps nominal sampled source times and explicitly declares the
FPS normalization; it does not assert unaltered source PTS. Originals were preserved.

## Actual observations and deferred semantics

Inspected player/ball frame 39. Player boxes often cover visible people, but the
model confuses role labels and includes false observations. The ball-only model
also boxes lights, reflections and field/background details; several simultaneous
high-confidence ball candidates are visibly not the moving match ball. Thus
80 positive frames is only an execution statistic, not precision/recall or tracking
accuracy. No confirmed dribble, completed pass, save, goal or player identity was
derived from these boxes. No numerical event-accuracy claim is possible without
manual labels and validated temporal association.

The user proposes beating opponents, passing sequences ending in shots and
shots followed by keeper saves. The checkpoints classify objects; they were not
trained to judge those sequences. Epoch metadata records 100 player / 50 ball epochs
at 1280 pixels, not proof of the original training split or complete recipe.
Before scaling, label positives/negatives and compare geometry/ROI, temporal
ball continuity and role/identity assignments. Owner blue/goalkeeper hints alone
remain insufficient for personal attribution.

A separate RAM admission check used a conservative, unmeasured 3 GiB estimate for
the existing local vision runtime. Nexo rejected it with
insufficient_ram_admission before any model inference; its project High is 2 GiB.
This is an admission-policy result, not measured Qwen RAM/VRAM or a model failure.
No new Ollama service or vision call started and no memory limit was increased.

Artifacts: `<data>/outputs/football-detection-pilot-20261025/` contains
player-detections.mp4, ball-detections.mp4, annotated PNGs and detections.json.
Transient download/inference logs and vision-admission.json remain only under
`~/home.codex/tmp/football-pilot-20261025/`; all temporary/cache environment paths
were explicitly set there. Models, footage and private reports remain outside Git.
No unchanged application tests or full-match processing was run.
