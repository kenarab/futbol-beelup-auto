# Return to the accepted consensus illustration

Owner14:05–14:07ART rejected generic/stick player rendering, reiterated the earlier
consensus sweep/illustration and shadow removal, and questioned team assignment
including a possible green shirt on black. FE-006 was written before changes;
TA-001 marked rejected as the main visual output, retained as diagnostic. The
owner's team hint is separate provisional appearance feedback, no forced identity.

Baseline is the actual FE-003 consensus replay, original cached100source RGB
frames938.003..941.964, eight original consensus depth keys, raised camera path,
natural color and original OpenCV stylization40/0.25 +360x270nearest presentation.
The final before.mp4 SHA7f621b96a515e02769a12246f591e4f151b01b7937529d7dd518d833933ee7be
matches the previously publishedtoon.mp4 byte-for-byte. No schematic bodies,
billboards, new pose/height reconstruction or replacement3D model introduced.
This is a local pre-kickoff4s correction, not delivery of the full900s.

Auxiliary person segmentation: official Ultralytics YOLOv8n-seg7071756B, pinned
a7cd8f929e1903d78a12a48efecab430209f18dc46cb96c3599a5980c63c423c. Existing
Ultralytics/AGPL runtime, no dependency installation. Segmentation only protects
real body RGB/ranges from shadow treatment; it supplies no player shapes/identities.
Queued runtime worktree559f51d4e128e0564b54f0cd6adbeb84a880b0a6 remained detached/
clean/frozen, common-dir and ownvenv preserved, contract797e9944…54, locka519a901…76.
CPU preflight loaded the segment checkpoint, CUDAfalse, peak697610240B;3header
tests passed. No CUDA outside Nexo or extra model/reviewer agent was used.

Admission initially waited because clean active cache remained charged in the
empty slice. OneCPU-only frame was measured separately to ground a possible2GiB
estimate:861835264B peak,1.4572s,CUDAfalse. That proposal was NOT used: no v2,
cancellation or budget reset. Cache naturally became inactive and Nexo admitted
the original2.25GiB/4096MiBVRAM/600s one-attempt v1. A drafted Nexo cache-accounting
patch was withdrawn without activation; no infrastructure change was required.

Nexo keyfutbol-beelup-auto:consensus-person-masks-20261123-v1 completed/exit0,
100nonempty512x512masks, exact risingPTS938.003..941.964.26,215,220B output SHA
ab5bebf517f63118313b46dbb34333e5c7240c65501f308a9d1c87352b73e0b6. Nexo939e152
reports inference3.6665s,worker4.3224s,queue17.8720s,RSS1.6767GiB, sampledVRAM302MiB;
kernel2/4/1 restored and slice empty. Per-process191syscw/26.23MB; this exceeds
the1call/s aspiration, includes non-file IO and does not imply per-row flush/fsync.
Mask output buffered4MiB with3s/close flush. No second GPU attempt/inference.

CPU correction compares three bounded variants over the same data. Variant1
combined semantic masks and old detector fallback rectangles; many rectangles
shielded cast shadows mistaken as people. Variant2 removed near-body rectangle
truth, kept semantic-mask dilation and protected the distant upper125source rows.
Both flattened accepted shadows to an estimated ground plane but visual checks
showed unwanted broken edges. They remain local, not selected/published.

Selected variant3 changes color only: ALL consensus ranges preserved. MOG2
foreground/shadow labels propose candidates; Rust independently checks dimmed
ground chromatic consistency/no protection. Exposure-normalized reference from
six fixed-camera frames; ratio0.12..0.97/residual<0.04, components<6pixels removed.
The wider local threshold is experimental under semantic protection, not a general
shadow/person classifier. Do not equate green color with ground. Bright ball/shoes
protected, and first green/dark torso check passed. Upper125source rows unchanged.
Ground plane is used only as a validity gate in this selected variant, not to
modify geometry. No lamp positions/heights or global lighting model confirmed.

Selected result:100native source frames retained,4.000s output25fps.592..2004
source512pixels changed per frame,mean1385.82. Runtime asserts protected RGB/range
changes0, outside-accepted-mask changes0, ALL range changes0. Those invariants
are conditional on the provided masks; they do not prove mask completeness.
CPU preparation/render/styling/frame/decode checks49.9913s,peak503271424B. Report
before476148B,after472114B; the before is exactly the preferred prior artifact.
Visual sample at frame40 shows the large side shadow reduced, both near figures
and ball retained; some shadow edges/artifacts remain. Entire-clip/perceptual and
full-court accuracy are not established by agent screenshots or numerical checks.

Checks:23Rust unit tests including protected green/dark kit, bright-ball rejection,
mask-speckle filtering and existing camera/consensus/raster tests;3CPU header tests;
Python/shell syntax and whitespace checks. Each viewing video100frames/4s and full
FFmpeg decode. Chromium static report: three H264 movies,35presented over1.5025s,
3dropped during that interval/7cumulative, no JS exception. Do not claim zero-drop
browser playback. Original source/movie frames were not omitted by this encoder.

Frozen report11files2207277B, manifestff4ef876d8afb40b5a643237b1834799fa141331eb8ac9d788d5f19d848b2b8b.
Static/local scripts-free report, before/after/comparisonMP4 and representative
masks/posters. No weights/raw masks/source blocks published. Request Nexo under
Fútbol after Chrome/hash closure; publication receipt pending at audit creation.
Acceptance of shadow quality and extending the accepted model to900s remains open.
