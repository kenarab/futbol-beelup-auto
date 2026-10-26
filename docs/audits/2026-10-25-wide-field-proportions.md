# Wide-field proportions and projection review

Authority U18; specification and primary references recorded before implementation.
Input implementation d1839fe, same source35379808 at900.48s (nominal20:20 on
2026-09-14), extracted SHA5ff7a767fff9278e7b482eb39c364cabee41175390656f90552c38f0d81b54a8.
Input geometry SHA3fff2f0f9e46d67dd538add06883392686a9508be088c9d884da921d0b6ac9c3.
Physical goal dimensions remain unknown; optional owner question is pending.

No x/y focal mismatch was found in the earlier square-pixel map. The gnomonic
horizontal mapping tan(longitude) expands angular intervals near the edges;
138degrees is a plausible contributor to oversized lateral goals. This is a
local mathematical diagnosis, not proof that the provisional lens is correct.
The source model remains f363/center512 and the previous gravity basis unchanged.

New code experiments/wide_projection_review.py implements basic Pannini d1:
x=2tan(longitude/2), y=2tan(latitude)/(1+cos(longitude)). Normalization uses one
focal scale for both axes, with fixed horizontal FOV138 and1280x720. Consequently
central pixel scale increases versus the old rectilinear view; no independent
horizontal/vertical image stretch is applied. Local d0 views rotate yaw to each
measured goal center, keep gravity and70degree FOV, and adjust vertical principal
point to center the target. All candidates use one OpenCV INTER_LANCZOS4 remap
from the original, CPU2threads, with no model/upscaling/GPU/video work.

Image chord measurements (not physical width/height):
{
  "reference": [
    {
      "side": "left",
      "crossbar_endpoint_chord_px": 179.89196176446023,
      "mean_post_endpoint_chord_px": 52.92190821894236,
      "apparent_chord_ratio": 3.3991964352500696
    },
    {
      "side": "right",
      "crossbar_endpoint_chord_px": 195.4592121965309,
      "mean_post_endpoint_chord_px": 52.92458826420096,
      "apparent_chord_ratio": 3.693164531026548
    }
  ],
  "candidates": [
    {
      "name": "pannini-wide",
      "goals": [
        {
          "side": "left",
          "all_endpoints_visible": true,
          "crossbar_endpoint_chord_px": 97.93956532337772,
          "mean_post_endpoint_chord_px": 61.13231579489191,
          "apparent_chord_ratio": 1.602091529658056
        },
        {
          "side": "right",
          "all_endpoints_visible": true,
          "crossbar_endpoint_chord_px": 103.93389231341865,
          "mean_post_endpoint_chord_px": 60.66763418850795,
          "apparent_chord_ratio": 1.7131687052518438
        }
      ],
      "black_fraction": 0.03641167534722222
    },
    {
      "name": "left-perspective",
      "goals": [
        {
          "side": "left",
          "all_endpoints_visible": true,
          "crossbar_endpoint_chord_px": 136.19632263471667,
          "mean_post_endpoint_chord_px": 87.04755669876837,
          "apparent_chord_ratio": 1.5646197067429428
        }
      ],
      "black_fraction": 0.33334092881944444
    },
    {
      "name": "right-perspective",
      "goals": [
        {
          "side": "right",
          "all_endpoints_visible": true,
          "crossbar_endpoint_chord_px": 148.79983533251396,
          "mean_post_endpoint_chord_px": 86.42059056035731,
          "apparent_chord_ratio": 1.7218099803262759
        }
      ],
      "black_fraction": 0.16900499131944444
    }
  ]
}

All three images and same-2x goal details were visually inspected. Pannini reduces
lateral goal width but changes central scale and omits near ground. It can curve
transverse field lines and is unsuitable as an unmodeled metric image. Local
views exclude the opposite goal; black-pixel proxy fractions33.33%left/16.90%right
reflect missing source coverage/shadows, not lens calibration. The fixed views
do not implement ball tracking. Do not select a physical target ratio from the
image measurements or assume the source goals are standard size.

Two targeted tests passed0.029s: d0 map matches previous rectilinear map, ray
forward/inverse roundtrip, ideal vertical preservation and angular compression.
Command: .venv/bin/python -B -m unittest discover -s experiments
-p test_wide_projection_review.py -v. No unchanged GPU/application tests repeated.
Routine elapsed0.9411s for three maps/remaps/writes excluding interpreter/import
startup; not a video or GPU-throughput benchmark. Exact transforms/post mappings
are in projection-review.json under the external output folder.

Primary sources and local recommendations are separated in the spec and report.
Hugin supports the wide-view tradeoffs; OpenCV documents intrinsics/distortion,
rectification and output maps. The Pannini2010 publisher search record supports
its wide-angle motivation; direct publisher fetch returned403. No football-model
training/input compatibility claim follows from these sources. Recommended local
workflow: calibrated local perspectives for action views, wide context view,
coordinate/time traceability, independent-line/known-geometry validation before
upscaling and bounded queued GPU benchmark. Repeated static frames alone do not
supply diverse calibration-target poses.

Distinct read-only review: Codex gpt-6-astra found no blockers, verified seven
registered files/hashes/size limits, formula/inverse, metadata/source/template,
image measurements and explicit limitations. Viewer code unchanged; prior19
Nexo media/browser tests reused. Geometry acceptance remains pending.

Concurrent integration: another session committed shared project-media.json as
Nexo601bd9c while our content/registry review was in progress, including the
prepared Fútbol group together with its own Eternauta group. Preserve that
commit; no history rewrite or unrelated data inspection. Our distinct review
covers only Fútbol; our spec/evidence will be committed separately. Nexo's owner
was notified, asked its other session to coordinate and confirmed no own writes.
Publication is checked separately; HTTPS evidence will be appended after reload.

Delivered at 2026-10-25T21:05:02-0300: root/overview/catalog200, all seven
new files200 with exact hashes, unauth report/overview401, unknown image404,
old hash artifact200. The initial root probe showed that our new group was not
yet loaded. After coordination, this task restarted only project-files.service
once; Nexo and Eternauta confirmed no duplicate reload. Registry commit601bd9c
is preserved; separate Nexo scope/evidence commit d4de859 records only Fútbol.
Proof: ~/home.codex/tmp/projection-review-20261025/published-verification.json.
URL: https://192.168.1.99:8870/media/futbol-projection-proportions/report.html.
No old report removed; physical calibration and owner approval remain pending.

Reproduction (explicit paths; export task TMPDIR/TMP/TEMP first):
.venv/bin/python -B experiments/wide_projection_review.py
--source <data>/outputs/vertical-goalposts-20261025-35379808/source.png
--geometry <data>/outputs/vertical-goalposts-20261025-35379808/geometry.json
--output ~/home.codex/tmp/<new-task-output>.
