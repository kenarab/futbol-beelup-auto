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

Result, actual resource measurements and restoration evidence will be recorded
after Nexo reports terminal state. Full900s conversion is not complete.
