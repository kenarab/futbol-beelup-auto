# Candidate football model weights

Retrieved and downloaded 2026-10-25 after explicit owner authorization.
These are candidate checkpoints: the player/ball detectors completed a bounded
local baseline; pitch and SigLIP weights are downloaded but untested. Successful
inference does not establish accuracy on this fisheye five-a-side footage.

The official [Roboflow Sports setup script](https://github.com/roboflow/sports/blob/main/examples/soccer/setup.sh)
links three public Google Drive assets. HEAD requests to those exact file IDs
returned `application/octet-stream`, named attachments and these Content-Length
values. A subsequent explicitly authorized download verified these byte counts:

| Purpose | Local alias in the example | Published attachment | Bytes | Decimal GB |
| --- | --- | --- | ---: | ---: |
| Ball detector | football-ball-detection.pt | football-ball-detection-v2.pt | 136,786,099 | 0.136786 |
| Player detector | football-player-detection.pt | football-player-detection-v9.pt | 136,802,409 | 0.136802 |
| Pitch keypoints | football-pitch-detection.pt | football-pitch-detection-v9.pt | 140,212,306 | 0.140212 |

Total: **413,800,814 bytes, approximately 0.414 GB**. Links/file IDs come from
the publisher's setup script, not an independently selected generic YOLO model.
Content-Length measures download size; it does not measure VRAM. Downloaded
files and `sources.json` live in
`/home/alephbet/home.codex/data/futbol-data/models/football/`.
Local SHA-256 identities (no publisher digests were supplied for these Drive files):

- Ball: `678fbad05134f19c5094cb8d273812ec9c6691228180d46832551ecf99ed2912`.
- Players: `75b09c377fbf9d0791d23f6cfb689f5aed6eaa43a6818bd1fb884cf7507fffaf`.
- Pitch: `28f68f7c4056d6d9b137efd2e7ab5f3c494039380c63831649126ced25628b36`.

## Team classification and tracking

The example's [team classifier](https://github.com/roboflow/sports/blob/main/sports/common/team.py)
uses `google/siglip-base-patch16-224`, UMAP and KMeans. The publisher's
[model.safetensors](https://huggingface.co/google/siglip-base-patch16-224/blob/main/model.safetensors)
is **812,672,320 bytes, approximately 0.813 GB**, with published SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
The downloaded safetensors file matched that publisher digest. The pinned
Hugging Face revision is `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`;
config/preprocessor JSONs add 800 bytes. It lives in the `siglip-base-patch16-224/`
subdirectory. The publisher also stores a PyTorch `.bin` version; it was not fetched.
This size is for the published checkpoint file, not only the vision tensors
retained by `SiglipVisionModel` after loading.

Three detectors plus that checkpoint total **1,226,473,134 bytes (1.226 GB)**,
excluding tokenizer/processor files, packages and caches. Team separation does
not establish player names, and blue/Argentina shirts require match-specific
review. ByteTrack itself adds no neural-network checkpoint; it consumes detector
outputs. Optional re-identification systems are separate models.

SoccerNet Game State Reconstruction is a multi-component pipeline, not a single
weight file. Its default config includes detection, re-identification, jersey
recognition and pitch/calibration modules. No complete SoccerNet checkpoint set
has been selected here, so no total disk/VRAM figure is claimed. Qwen3-VL 4B is
already installed separately: the local Ollama manifest lists a 3,295,612,832-byte
model layer, approximately 3.30 GB. That is not a validated football-event model.

## Training scope and observed limits

Roboflow's soccer example documents processed DFL/Bundesliga broadcast footage
as its dataset source. This is source context, not a verified per-checkpoint
training-data audit. Loaded player-checkpoint metadata lists 100 epochs,
1280-pixel training size and classes ball/goalkeeper/player/referee. Ball-checkpoint
metadata lists 50 epochs, size 1280 and one ball class. These are object labels,
not goal, save, completed-pass or good-dribble labels.

The ten-second CUDA baseline completed for both detectors, but inspected frames
show lights/reflections/non-ball objects labeled as balls and confused person
roles. Eighty frames with detections is not eighty correct detections. The user's
event criteria need validated ball/player tracking, source geometry/coverage and
manually labeled temporal examples. The local vision-language comparison was
not started: its conservative unmeasured 3 GiB RAM estimate failed the existing
Nexo admission rule. This is not a measurement of the model's actual RAM needs
or proof that the NVIDIA card cannot run it. Limits were not increased.

Lanczos is the mathematical interpolation baseline and has no trained weights.
The recorded upscaling pilot used OpenCV Lanczos4 on the CPU; only the two
Real-ESRGAN variants performed neural-network CUDA inference.

HTTP/Hugging Face metadata evidence remains under
`~/home.codex/tmp/comparison-publish-20261025/`; download records and the bounded
detector evidence remain under `~/home.codex/tmp/football-pilot-20261025/` and
the external output root. See [baseline evidence](audits/2026-10-25-football-detectors.md).
