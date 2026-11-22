# Maximum-quality GPU pilot: corrected admission preparation

Owner request: 900s of temporal3D,20:15–20:30 of the current demo match37434351,
GPU execution and measured runtime/resources. Full campaign is not complete.

Nexo rejected the initial4GiB RAM proposal before registration: MemoryHigh2GiB
cannot accommodate RAM4GiB plus30% admission allowance. No attempt was consumed.
Raw output must use the existing experiment disk rather than configured input data
storage. Initial monitor could silently lose GPU measurements; corrected here.

Allocation now matches the pinned upstream model_config/state but loads both state
and constructor on CUDA, avoiding duplicate full CPU copies. CPU fixture validates
all parameters bit-for-bit and rejects missing state keys. No model, precision,
view, token preset, quota or headroom change. Actual GPU equivalence/performance
remains unmeasured. New RAM1.4GiB is an explicit estimate, with sampled abort.

CPU baseline command: independent pilot `.venv/bin/python -B -c` importing
torch/cv2/numpy/scipy/MoGeModel, then torch.load of the pinned model with
map_location=cpu,mmap=True,weights_only=True, metadata/numel only. Observed peak
RSS634060800B; checkpoint tensor bytes1323606200,521tensors; CUDA initialized=false.
This does not estimate a full CPU model or establish GPU-run peak RSS.

Input/output root validation is separate. Existing ~/home.codex resolves
~/home.agents; ~/home.codex/experimentos resolves the existing experiment mount.
No alias created. Preserve input hashes; fresh output path only. Telemetry fails
closed on command/parse/thread/file errors, missing initialized CUDA PID or resource
exceedance. Final metrics mark failures even during interrupted work. One-second
sampling cannot guarantee instantaneous resource enforcement.

Checks2026-11-22: seven GPUworker unit tests passed, including exact tiny-checkpoint
CPU loading, mismatched keys, monitor timeout/missing PID/thread-file failures,
separate roots, runtime hash mutation, energy integration and model scope. Nineteen
scene3d regression checks passed. All tests ran with authorized TMP variables and
without CUDA inference. `git diff --check` passed. Nexo must review exact new SHA,
contract and detached checkout before registration/one-attempt submission.

Contract v2 SHA256:8e7b5c711e507aa5e72ed277ee3afa46d3f29c02c4229c27c44cf93f4275cdf9.
Resources: estimated RAM1503238553B, total-process VRAM5376MiB, PyTorch allocator
4608MiB, timeout600s,2frames,9views each, resolution_level9(3600max checkpoint
tokens),1024x768,FP32 geometry export, max_runs1. No CUDA run is claimed here.
