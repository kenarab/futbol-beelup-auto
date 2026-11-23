# Complete-window detector: measured first failure and corrected retry

Owner explicitly requests full900s now, accepts1GB and reiterates CUDA. The first
profile full-37434351-detector-20261123-v1 executed CUDA and produced two sampled
source frames900.04/900.52, six rectified-view predictions. It stopped on RSS
above1.4GiB. Observed RSS1772949504B versus scope MEMORY_PEAK1554280448B; these
accounting measures differ and do not establish kernel OOM. GPU used796MiB,
active32%; no GPU OOM demonstrated. Original max_runs1 and partial receipt retained.

Original cleanup could block on FFmpeg stdout and lose metrics after terminate/
wait timeout. Corrected bounded terminate, then kill/wait, exception recording and
thread/log closure before monitor/final metrics. Three CPU regression tests pass
for blocked/already-ended decoders and config path rejection before mkdir/import.

New immutable contract fc5db70123d6e39379164b3bb129c20c824d8b51cc85acfc01a8a08f0a1253ad
declares2.25GiB RAM honestly, same4096MiB VRAM/3584allocator/threeYOLO960views,
same1800samples/source900..1800. New outputdetections-v2, one<=600s attempt, no
reset of the first receipt. Requires the same temporaryHigh3.25/Max4/Swap1 and
restoration previously explicitly approved by owner at00:37ART. Current owner
full-run/CUDA instructions are the reason to apply that existing resource ceiling
to this corrected full-window pass, not increase it. Nexo reviews/admission owns
actual apply/restore; no CUDA launched from coordinator session.

Frozen previous lock kept at gpu-football-full-20261123.json; corrected lock uses
gpu-football-full-20261123-v2.json. Input video/weights/lens hashes unchanged.
No lower model/precision/view preset or CPU inference fallback. Full viewing
export and coverage checks remain mandatory after successful detector pass.
