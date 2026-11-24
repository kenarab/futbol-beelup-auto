# Full-window standing-surface diagnostic

Observed date2026-11-23,22:35ART. Owner asked for900s and connected standing
humans without duplicate bodies/shadows in the floor. This slice completes the
temporal diagnostic, not human reconstruction acceptance.

Inputs and pinned worker: commit1941c9faa45469b166883e399399ec696dfde88e;
GPU output experiments/futbol-beelup-auto/standing-900s-20261123/observations-run-02.
4500samples,PTS900.04..1799.87,54000inferences. Observations gzip36403860B,
SHA256c701265f12b97493c632927c558ae9f5888582b36ca05d6e7659dffda912fa43.
Nexo receipt standing-people-900s-20261123-v2 completed; worker956.3996s,
NN863.3385s, RSS1.8379GiB/VRAM938MiB sampled. Memory2/4/1 restored; no retry.

Rust CLI handles segmentation/pose exclusivity, multi-torso partition,
ankle-guided shadow-tail exclusion, mask components and calibrated upright
surface export. Python handles codecs and packaging. One photographic floor
is estimated from90person-masked samples, not current-frame body imagery.
5Hz texture uses exactly the same selected source frames as masks/UVs; original
25Hz movie is a separate reference. Hidden body shape remains a6cm assumption.

Engine export31.9337s; geometry3..17surface candidates,5308track fragments.
889/3600post-reported-kickoff samples have10figures; neither this nor the mean
proves correct tracking. Four-chain confidence and connectivity are diagnostics,
not observed anatomy. The scene has unresolved missed/duplicate/truncated bodies.

Reviewed package: experiments/futbol-beelup-auto/standing-900s-20261123/
reviewed-report-01,424382542B. Manifest
2f24df1e040d1fc485f65b0967fb6bb7c20950c401d11efc125e20020cc6b36a.
Chrome evidence: home.codex/tmp/football-standing-20261123/chrome-reviewed-01.
Seeks210/450/780/899, playback, camera retained, bounded2chunkcache,
nonvideo floor and noJS exceptions passed. SourcePTS respectively1110.081,
1350.095,1680.118,1799.070; sampled counts11/7/10/9. This is functional evidence.

Independent role reconstruction-3d-review inspected actual captures and rejected
delivery as a corrected reconstructed match. It permits a critical diagnostic
with the warnings visible before the viewer, uncertain counts and no accepted
identities. Its inherited coding-model identifier is not externally verified;
no claim of Fable/Astra review. Existing role invocation, no new reviewer launch.

Validation: rustc --edition=2021 --test experiments/ray_sweep_engine.rs;
30tests passed including shadow-tail exclusion, connected gap/noise handling,
multi-torso exclusive partition and no repeated pose assignment. node --check
on standing_viewer.js and check_consensus_viewer.mjs passed. Browser functional
evidence is separate from rejected anatomical quality. Publication goes through
Nexo with the frozen manifest; local checks do not prove HTTPS playback.
