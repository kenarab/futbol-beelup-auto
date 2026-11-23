# Full export binary-pipe correction

2026-11-23 02:31 ART. Source before correction:2fa6db6. Complete CUDA detector
output is preserved; no additional CUDA job was launched for this correction.

The first full CPU export stopped advancing. At02:27 the exporter and Rust child
were both blocked on pipe reads, while encoders awaited more input. The local
sandbox process namespace initially hid host processes; explicit host diagnostics
were used only for the owned export PIDs. /proc syscall and ptrace attach were
not permitted, so no syscall trace was obtained. SIGINT stopped the exporter;
finally preserved a failed status with356completed frames,382.60s wall and
423186432B Python peak RSS. The last buffered actor row was298. These are
different buffering/observation boundaries, not proof that frame299 was corrupt.

Rust's StdoutLock is line buffered; a binary pixel suffix can remain buffered
while the parent awaits a complete frame and the child awaits its next input.
The corrected renderer explicitly flushes only the IPC stdout after each full
frame. Disk motion logs remain buffered and flushed every3s. The Python driver
also registers SIGUSR1 faulthandler for diagnostics of future owned runs.

Verification: rustc --edition=2021 --test experiments/ray_sweep_engine.rs,
14checks passed; optimized binary rebuilt with rustc --edition=2021 -O.
Real source/detections/lens/pose pipeline then completed500native frames across
the previous stall:900.04..920.152s,20.152s presentation,500decoded outputframes,
18.2098s wall,423186432B Python peak RSS,9661061B package. Renderer completed
all500frames in16.4234s with5..17modeled candidate people, no accuracy claim.
Input detector remained the completed1800samples/5400views. No output from this
internal20s validation was published or offered as the user's deliverable.

The full22488frame/900s export was restarted in a new noncolliding directory
complete-export-v2 at02:29. At02:31 it had passed4258frames. Full-duration,
complete-decode, final size, visual acceptance and portal publication remain
separate checks; this correction's bounded success does not establish them.
