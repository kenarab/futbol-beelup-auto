# GPU pilot preparation,2026-11-22

Owner authorizes current match37434351,2November2026,recording20:00, wall-clock
20:15–20:30/source900..1800; highest-quality GPU3D with resource/cost measurement
and cast-shadow/light validation. Contract:FE-003-gpu-2015-2030. Full900s remains
pending measured feasibility, compact storage and validated shadow preprocessing.
No CUDA execution is claimed by this preparation.

Eight lossless original frames with exact PTS/RGB/file hashes are in external
gpu-2015-2030-20261122/inputs/source-frames.json; only900/1500are pilot inputs.
Model source925b8ed835a7a9cdb7578ba15c658a0afc969030. ViT-L normal weights copied
to canonical data storage,1323815904B,SHA256
280741fd09bc3f403ccff9967784c2a391b52d2c0742ae3efdb21d9f90cc1a01.
Highest infer resolution_level9,9views1024x768,FOV80,official mixed precision;
FP32 point/normal export and central visible-surface PLY samples, no drawing/SR.

Independent runtime copied into authorized TMP, about7GiB/224.09s setup; no shared
venv/editable main-project .pth. Exact cached MoGe/utils3d/SciPy/offline HF overlay.
Lock includes module hashes/versions, source trees and project helper/launcher.
Initial CPU-only preflight verified torch.cuda.is_initialized()==False; repeat
the final locked launcher after relocation. No environment/model download.

Nexo checkout patch v2 independently reviewed on isolated diffSHA256
0416fc59d469544b238903d024ba383b0885e5451f1eeceda42bc6a07a221dbf,
base153bdd79039a17454cb8302c81609b331007ecea; no new blocking finding in scope.
Nexo commitdec5ef9, reported29final/42prior tests not rerun here. Same Git common
dir, detached/HEAD/clean/entrypoint/lock guards, original project/quota retained.
Review/receipt:~/home.codex/tmp/nexo-gpu-checkout-review-20261122/.

Estimated pilot reservation5376MiB:4608MiB PyTorch allocator cap plus768MiB driver
estimate; not measured requirements/physical VRAM enforcement. Current6144MiB
headroom leaves only5538MiB from the reported11682MiBfree, no guarantee of admission.
RAM4GiB,timeout600s,2source frames,one attempt. OOM/interrupt explicitly recorded;
no retry, quality reduction or CPU fallback. Profile still needs Nexo review/alta.

Worker captures load/frame/view GPU-event/wall times, CPU/RSS/CUDA peaks, buffered
NVML process/board memory/utilization/power samples, IO/output hashes and boardWh.
Energy excludes CPU/whole PC and no tariff is invented. Launcher sets all temporary
and cache paths before Python starts; fixed contract SHA in argv protects inputs.
Checks:3CPU worker guard/energy/hash tests and19existing scene3d regressions passed;
shell syntax passed. Peak resources and actual3D data require admitted execution.
