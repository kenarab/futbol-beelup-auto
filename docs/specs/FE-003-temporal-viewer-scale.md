# FE-003: comparable temporal display of existing3D outputs

Authority: owner continuation request2026-11-22. Scope is a CPU-only correction
on existing saved arrays while Fable researches public literature. No model or
GPU inference, installation or public publication. Original NPZ/JSON preserved.

Observed: scene3d_page.quantise divides each frame's points by that frame's
median radius. Existing eight ViT-L9-view frames938–941.5s produce display
normalizers changing from-22.355% to+25.605% against the first. This is a display
normalizer statistic, not proven scene-depth drift: composition and masks change.
A low-RGB-change subset is a diagnostic proxy, not manual ground truth.

Behavior: use the first available requested frame as a fixed normalization
reference per model across the sequence; expose reference source time/value and
current raw median radius. Default display is fixed between frames. Optional
per-frame normalization must be labeled presentation-only and must not replace
the exported reference. Keep point/view cleanup unchanged in this slice.
Depth-color range should also stay fixed from the first frame of each view/model
so auto-ranging does not hide temporal differences. Mark inherited per-view
scale alignment as still present and legacy times as requested, not measured PTS.

Quantization must handle constant-radius sets without deleting all points,
filter invalid/nonpositive points and reject empty clouds. Finite positive
normalization required; no silent saturation of integer coordinates. Tests
include a static/known-scaled sequence, constant-radius data and empty/invalid
inputs. Preserve no-network viewer behavior and source-to-view conventions.

Implementation is limited to the existing Python exporter/template, a targeted
legacy-experiment correction rather than a new durable engine. The prior Rust
integration boundary remains; no orchestration/platform rewrite here. Retain
existing viewer design, adding only a scale control and short labels.

Acceptance/checks: .venv/bin/python -B -m unittest discover -s experiments -p
test_scene3d_probe.py -v; JavaScript syntax if node available; generate one new
self-contained local HTML from the same existing eight arrays and pinned vendor
libraries, no overwrite of previous report. Verify fixed reference metadata,
input hashes/unchanged originals and no external loads. Browser3D interaction
is a separate validation if local browser tools are available. Build/doc results
and limitations recorded in an audit; no repeated neural inference.

Implemented and CPU-checked:19 scene3d tests, eight existing viewer tests and Node
syntax passed. New local report includes8frames/9views with fixed references;
HTTP200/hash/listing confirmed on loopback. Browser rendering/owner visual review
pending. Exact results and limitations in the temporal-display audit and JSON.
