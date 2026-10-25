# First football-event experiment

Status: detector slice executed; event quality inconclusive, further expansion
awaits owner visual review of upscaling. Local vision-model RAM admission failed
without starting inference or changing limits. 2026-10-25. Authority: the user's follow-up
authorizing weight downloads and experiments after visual upscaling delivery.
Evidence: `docs/audits/2026-10-25-football-detectors.md`. The owner subsequently
reported that visual upscaling validation has not yet occurred; HTTP delivery
and completed detector execution are not presented as that acceptance.

## Purpose and limits

The owner proposes: a player beating several opponents while controlling the
ball, a passing sequence followed by a shot, and a shot followed by a goalkeeper
save. These are candidate criteria to test, not labels the object detectors were
trained to output. Keep event candidates, confirmed events and score separate.

First prepare the three explicitly inventoried football checkpoints and the
SigLIP checkpoint without another download confirmation. Retain official URLs,
sizes and local hashes under the external model root. Do not fetch a dataset,
train/fine-tune weights or silently select another model. No additional hosted
model execution is needed for downloading or running deterministic workers.

After the upscaling comparison is reachable in the requested LAN viewer, run one
GPU worker on CUDA0, sequential player and ball inference on at most ten source
seconds at 8 sampled FPS (at most 80 sampled frames per detector). Batch 1,
explicit resolution/confidence, at most ten aggregate inference minutes and a
fifteen-minute external timeout. Preserve source PTS, immutable originals and
output identity. Use the registered project's memory-quota launcher if available;
do not raise limits automatically. Stop on resource/model errors with evidence.

Output: annotated viewing clip, detection JSON with class names, boxes, confidence,
source times and explicit missing observations; model/source hashes and runtime/
peak-memory report. Confirm inference runs locally and that input/output mappings
and short-clip decode pass. Static detections do not prove a dribble, completed
pass, shot, save or goal.

Inspect a contact sheet for a promising interval, label visible actions manually
and state whether the sample contains each proposed event. A missing positive
example makes that category inconclusive, not a detector failure or success.
Then propose candidate temporal rules from player/ball tracks and compare with
those labels. No automatic final score or personal attribution from shirt color.
On-ball play and goalkeeper actions may belong to the same player/role interval.

Any local vision-language comparison must be a separate explicit bounded pass
using the already installed qwen3-vl:4b, at most three short windows and six frames
per window, serialized on the GPU; record requests, model digest, time and errors.
Do not swap hosted models or launch an unbounded whole-match analysis.

Acceptance of the first slice is a reproducible detector/evidence baseline or a
clear inconclusive/failed result. Event precision/recall requires manual positive
and negative examples; no training accuracy or football-event ability is inferred
from successful model loading.
