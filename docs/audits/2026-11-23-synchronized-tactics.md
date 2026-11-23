# Synchronized team structure and schematic3D

Owner09:52ART feedback: previous full movie did not demonstrate useful3D. New
TA-001 contract written before implementation; keep simultaneous top view by team
and analyze formation structure as a possible good-play signal. This is a new
linked visualization over cached data, not a claim that the previous movie was
a successful volumetric reconstruction.

Inputs: full37434351 source900..1800, FE-005 actor/source boxes, approximate foot
coordinates/calibration, all22488source/presentation timestamp rows, cached1800
detector instants and existing full MP4906358e5…96af. No new neural inference,
model download, GPU profile, queue submission, memory override or paid model.
Dailyfetch already succeeded earlier2026-11-23; no remote integration performed.
Quota-window tool unavailable; no percentages inferred. No reviewer agents used.

Rust CLI --tactics owns overlap deduplication, motion-gated provisional tracking,
retrospective shirt-evidence aggregation, team descriptors and candidate gating.
Python/OpenCV streams selected RGB and computes photometric evidence. --shirt-maps
maps the matched calibrated detector-view torso region to original-source pixels.
JS only decodes/render/synchronizes; no duplicated tactical predictor in the web.
Pinned existing MITThree r128/Orbit reused with their SHA256 checks, no CDN.

CPU variants were bounded to1800frames and reused source data: rectangle sampling
28.6822s; assumed-height chest26.9328s; matched detector-view torso27.7871s. Peak
PythonRSS423186432B for these runs. Visual torso sheets exposed erroneous shirt
sampling caused by fisheye inclination and uncertain foot calibration. The final
method samples8x10positions at18..50%height/28..72%width of matched detector boxes.
It does not infer player identity or require assumed body height for shirt color.

Conservative reanalysis reused the third cached photometric input without
redecoding RGB:0.03077776s. Thresholds selected after exploratory crop inspection,
not held-out validation: white fraction>0.75; dark>0.25 andwhite<0.4; otherwise
uncertain except strong colored-shirt evidence. Track history needs4observations,
weighted evidence and dominance0.62; it is retrospective, not live forecasting.

Results:1800geometry instants, source900.04..1799.551s, presentation0..899.519744s,
max source sample gap0.691s.15649retained observations,1433overlap duplicates
removed,5787low-confidence/outside-foot observations rejected.3025track fragments
and10420provisional team assignments. This is availability, not accuracy. Foot
jitter, false/omitted detections and team errors remain substantial. No force-fit
to5+5 and no invented missing players. Existing video retains all source frames.

No post-kickoff frame passes exact5white+5dark+0unknown gating. Consequently zero
candidate good plays are announced. Team centroids/extents/hull area/nearest-rival
separation/geometric clear-link counts are exploratory descriptors of observed
subsets only. Width/area suppressed with fewer3players; opponent-dependent values
are suppressed if no opponents are assigned. No ball track, flight, possession,
expected goals, success probabilities or validated formation labels are claimed.

The viewer gives a900s reference movie, orthographic top canvas and true orbitable
Three scene with generic upright player meshes and3D goal rods. Feet map to the
same x/y in both views. Bodies assume height/shape; no inferred skeleton, anatomy,
facing orientation or hidden-side texture. Unknown teams use neutral diamonds.
Geometry is interpolated only across adjacent same-ID records with gap<=0.7s;
missing tracks are not connected over long gaps. Camera pose stays across time.
The initial instant is selected for balanced provisional team visibility, not a
validated highlight; the whole900s remains accessible. Source/presentation clocks
are separate. Warmup labels use owner's reported1080s kickoff, not a new detector.

Useful3D demonstration now has movable camera and inspectable schematic bodies;
it is not recovered photographic volume. Formation prediction remains an open
evaluation, requiring improved track/team/ball accuracy and held-out play labels.

Checks:21Rust unit tests including dedup/adjacent-player survival, ambiguous-shirt
neutrality, conflicting history, hull area/collinearity, blocked versus clear
segments and warmup/coverage gating. FourPython tests cover valid1800timeline,
truncation/trailing/backward source time, falsecomplete5v5flag, black/white/turf
photometry. Node/Python syntax and whitespace checks passed. Real binary decoder
verifies finite/bounded positions, unique per-frame IDs, team/count consistency,
strict source times and full-length stride. Real-browser release passed nine
checks: actual3D player groups/1314triangles at450s, orbit,1800/900s timeline,
same top/3D positions, seeks120/450/780/899, source clock within1s, camera retained,
play advances geometry, no JS exceptions. This does not measure tracking accuracy.

An additional overview screenshot harness initially compared a fractional seek
target with browser-rounded time at a geometry boundary. Its assertion was fixed
to compare the frame with actualvideo.currentTime; product bundle was unchanged.
Primary release checks had already passed before this supplemental capture.

Frozen release: experiments/futbol-beelup-auto/tactics-viewer-20261123-release,
five files1307781B; manifest4307ad36e3ef2ec2b071d1ec27abf038352539a17aa60722904197d6af708100.
Three scripts/one binary explicit per-group; existing MP4 same-origin video src,
no fetch/CDN/inline script or raw observation publication. Client bound64generic
mesh groups/shared geometries; target32MiB data excludes browser/WebGL base and
is not total-process measurement. Final21st cfg(test) case added after runtime
binary build; production Rust functions unchanged. Source/binary hashes retained.

Nexo preflight confirmed contract already supports this bundle without server-code
change. Publication goes through Nexo's existing registry/auth/TLS/CSP, no new
service or root. Publication receipt and owner acceptance remain pending here.

Nexo confirmed publication at10:22ART:
https://192.168.1.99:8870/media/futbol-team-structure-20261123/index.html
Index:Fútbol at https://192.168.1.99:8870/reports. Nexo reports fiveGET200/hash/
MIME, exact per-resource script/binaryCSP, TLSCA+hostname, anonymous401,
unregistered404,POST405, binary206. Existing movie reused withHEAD200/range206/
anonymous401, original staticCSP unchanged, no extra media copy. Only viewer
restart; no infrastructure code, GPU or quota change. Transport checks attributed
to Nexo, not repeated by this coordinator. Nexo evidence/commit closure follows
separately; the served link and checks are already confirmed. Human acceptance
and tracking/team accuracy remain pending.
