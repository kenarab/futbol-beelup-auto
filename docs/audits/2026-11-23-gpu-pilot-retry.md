# Owner-authorized second GPU pilot

Local2026-11-23 00:37ART owner "si" explicitly approves the question about raising
host-RAM MemoryHigh2to3.25GiB temporarily and restoring it after the second pilot.
Owner previously allowed up to6GB of GPU memory and reiterated "Intenta usar la
gpu". This is distinct from increasing the system-RAM quota. No higher GPU limit
or lower model/view quality is needed or authorized here.

Frozen package reviewed by Nexo2026-11-22: proposal SHA256
f2ec53bac9d031a5f4b743c4bc091478ba8edd45d24fd6f46980562cfa54feef,
contract b14b485a804fcb111cee3f48d360569fc78ff2cc5005affd0ecabf7e65009fb8,
detached checkout cc293d5c8a24b2505c9168857083617533b542a7. Owner permission
updates execution authority, not the frozen source contract or historical receipt.
Nexo received the exact authorization at00:37ART and is responsible for recording
it, revalidating current state, applying/restoring limits and submitting one new
600s attempt through the existing queue. Original failed attempt remains consumed.
No CUDA launched directly from this coordinator session.

Resources: host RAM2.25GiB declaration, GPU5376MiB(5.637144576decimalGB), allocator
4608MiB, MemoryHigh3.25GiB/Max4GiB/Swap1GiB. Restore2/4/1 after terminal job, empty
slice and MemoryCurrent<2GiB, without forced cache drops; verify actual kernel.
Output: experiment disk gpu-moge-37434351-20261122/pilot-run-02.
Model ViT-L normal/nine1024x768views/level9/FP32 exports, two source frames unchanged.

Daily Git references: git fetch origin completed successfully(exit0),2026-11-23
00:38ART. No remote commits ahead of local HEAD at inspection; no pull/merge/reset.
Existing main-checkout modifications preserved. Pilot checkout remains trackedclean.
No quota-query tool available in this session; no percentage/budget inferred.

## Result and restoration

Nexo key futbol-beelup-auto:moge-max-two-frames-20261123-v3 completed/exit0.
Queue start1795405273.1996086/end1795405325.793007,52.5934s. Model process44.2004s;
monitored work28.7200s, cold load1.3011s, frames14.7277/12.2944s. All18views
completed at the frozen maximum preset. Nine-view inference on second frame
2.6715989s; per-view warm times about0.294s, first cold inference1.8727s.

Observed GPU process max2778MiB, Torch allocated peak2650735616B/reserved
2728394752B. RUSAGE RSS2188591104B; sampled RSS2189049856B. Whole-board sampled
energy0.454584Wh, excludes CPU/system and includes unrelated board activity;
not a monetary or marginal-model cost. No monitor failure or CPU fallback.

Eight files total339712764B: two NPZ, two central PLY, two view metadata, resource
samples and final metrics. All recorded seven output hashes/lengths verified;
final metrics hash61e792e22fc648edebbd7c49e3c72951a90bdefe440775acbcbcce4aa1134bee.
All18NPZ views have1024x768FP32 points, uint8RGB, expected masks and finite valid
points/normals with orthonormal rotations. PLY framing/count/finites verified.
Validation report is retained in adjacent gpu-pilot-validation.json; original
useful metrics in gpu-pilot-metrics.json. These checks do not prove3D accuracy.

Nexo confirmed restoration2/4/1, empty slice, restore_requiredFalse and kernel
values2147483648/4294967296/1073741824. Evidence commitca3fcc7:
evidence/futbol-moge-second-pilot-result-20261123.json and
evidence/futbol-moge-v3-temporary-memory-20261123.json in Nexo. No extra GPU runs.
Full900s conversion is not complete; raw diagnostic output is unsuitable for
scaling. Lossless fused native-depth feasibility is a separate CPU-only slice.
