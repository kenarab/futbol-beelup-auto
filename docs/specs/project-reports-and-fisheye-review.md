# Project reports and fisheye review delivery

Status: delivery validated, geometry review pending, 2026-10-25. Owner: @agente_coordinador (Futbol content);
Nexo owns authenticated viewer transport and project grouping.

Authority: owner request to see these views as a report, group each project's
reports on the page, and possibly remove obsolete reports later. Subsequent
question asks whether fisheye correction can run on GPU. These supplement U13/U14;
geometry acceptance and mandatory Nexo GPU dispatch remain in force.

Scope: publish a Spanish static report with original, fitted wide/local and
line-point images. Explain provisional geometry, CPU-only previews, rejected
older experiments, actual timings and the next planned x2plus comparison budget.
Register hashes in Nexo; group registered media and existing reports by project
on /reports and expose that grouping from the landing page. Retain historical
links, authentication, MIME, hash checks, ranges and existing GoAccess catalog.
Mark superseded comparisons obsolete; do not delete files or run GPU tasks.

Acceptance: authenticated HTTPS report and every image return matching hashes;
landing page and /reports expose Fútbol together with the existing projects;
current/obsolete labels distinguish the latest geometry from rejected examples.
Existing GoAccess artifact/filter routes remain available. Unauthenticated
requests remain401 and unknown media404. Targeted media/browser tests cover
entrypoint validation, grouping/escaping and HTTP navigation. Distinct review
precedes activation. Delivery is not owner acceptance of video geometry.

GPU design decision: reusable sampling maps may be applied with CUDA using
PyTorch grid_sample, then x2plus; not implemented or benchmarked in this slice.
Source: official PyTorch grid_sample documentation retrieved2026-10-25,
https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.grid_sample.html.
It documents sampling by input/grid coordinates and a CUDA backend. CUDA
interpolation equivalence to the current FFmpeg Lanczos previews is unverified.

Verification evidence will be recorded in docs/audits/2026-10-25-project-reports.md.

Delivered after distinct Codex gpt-6-astra review and targeted Nexo tests.
Implementation bfe7952, activation evidence cfa177e in Nexo. Authenticated TLS
verification passed for the grouped overview, report and all registered files;
see docs/audits/2026-10-25-project-reports.md. Owner geometry acceptance and the
GPU remap implementation/benchmark remain pending. No GPU jobs were launched.
