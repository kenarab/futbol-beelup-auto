# Partial vertical-goalpost correction

Authority U17; spec preceded implementation. Source:35379808 original combined
source SHA294f0c996c916818c66a33a931960ab169a029d6b4d7d726fee57be6190cc27d,
time900.48s (nominal20:20,2026-09-14), extracted image SHA
5ff7a767fff9278e7b482eb39c364cabee41175390656f90552c38f0d81b54a8.
Fixed equidistant hypothesis f363px, center512,512; no new optical calibration.

Implementation: experiments/vertical_fisheye.py with tracked config
experiments/configs/vertical-goalposts-20261025.json. Manually inspected four
actual goalpost endpoint pairs in source crops and post-points overlay. Three
fit vertical; left-far is excluded from that fit. All four directions influence
horizontal framing, so this is not a wholly independent validation set.

Unproject endpoints, estimate vertical from ray-plane intersection/SVD, refine
three endpoint tilt residuals with bounded Gauss-Newton steps, use a horizontal
camera basis and off-axis vertical principal point. Single remap from original,
OpenCV INTER_LANCZOS4, CPU2threads, wide138deg/cy100, local90deg/cy-100,1280x720.
The first three diagnostic renders had an unsuitable default heading and clipped
a goal. Final two use the angular bisector of projected goal directions. Five
stills total, within the revised six-still cap; rejected diagnostics preserved.

Final endpoint tilt degrees: left-near1.2835, left-far(check)3.2448,
right-near7.1749, right-far8.7537. Four measured posts visible in wide output;
both goals retained. Local view excludes goals. Near touchline visible in the
old wide view is cropped out by the new wide framing; more near-field ground
and stretched near players are visible. The output was visually inspected;
the remaining right-post tilt and changed near-player proportions prevent
claiming fully resolved geometry or owner acceptance. No before-angle accuracy
is claimed from manually estimated previous-image positions.

Threshold-black pixel fractions (all channels<=2; shadows count too, not a lens
validity mask): {"before-local.png": 0.0006640625, "before-wide.png": 0.07007052951388888, "local.png": 0.00038519965277777776, "wide.png": 0.06663845486111111}.
The worker's separate rectangular source-bounds metric does not measure the
black circular-source region. Exact config/basis/endpoint coordinates/timings
are in external geometry.json; preserve these with the report.

Verification: .venv/bin/python -B -m unittest discover -s experiments
-p test_vertical_fisheye.py -v:2tests passed,0.022s. They recover known vertical,
check an unfitted synthetic post, inverse-map roundtrip and degenerate evidence.
Actual two-view routine elapsed0.7218s including fit/maps/remap/image writes,
excluding interpreter/import startup. Not a video-throughput or GPU benchmark.
No GPU job, model call or full-video render ran. Earlier FFmpeg v360 was CPU;
new remap uses NumPy/OpenCV CPU. Installed FFmpeg has v360/remap but no GPU
variants of them; OpenCV4.14.0 build reports no NVIDIA CUDA support. PyTorch CUDA
sampling remains a proposed future path requiring implementation/benchmark and
Nexo queue submission. Nexo owner reports dispatcher activated at bdb1571, with
no Futbol profile; activation is a received report, not independently audited here.

Artifacts: <data>/outputs/vertical-goalposts-20261025-35379808/; template tracked
at experiments/reports/vertical-goalposts-20261025.html. Prior report and all
images preserved; new report explicitly partial/pending. Delivery review and
HTTPS verification will be appended after activation.

Distinct review: Codex gpt-6-astra, no publication blockers. It verified eight
regular registered files/hashes/limits and metadata/claims. Remaining acceptance
limits: framing also uses the fourth post; curvature between endpoints has not
been measured. The black-pixel fractions quantify only a proxy for empty regions;
context loss is described by the cropped near touchline, not a calibrated field
area ratio. This is an explicitly partial result, not completed geometry acceptance.

Nexo registration be52a16, activation evidence1fcd219. At 2026-10-25T20:27:48-0300
authenticated pinned-certificate HTTPS returned200 for root/overview/catalog and
all eight new files with exact hashes;401 unauth,404 unregistered, old hash
artifact200. Only project-files.service restarted. The original report is still
linked; the new report is first among pending Fútbol reports. All27 registered
files are preserved; only the eight new additions were re-fetched in this slice.
URL: https://192.168.1.99:8870/media/futbol-vertical-goalposts/report.html.
Proof: ~/home.codex/tmp/vertical-goalposts-20261025/published-verification.json.
