# Publish upscaling comparisons in the existing LAN viewer

Status: published and HTTP-verified; owner playback review pending.
Requested 2026-10-25; authority U8 in `docs/SPECIFICATIONS.md`.
The owner subsequently explicitly authorized the Nexo capability change. It is
implemented and activated in Nexo commit `05a2b8d`; the three videos and comparison
page are reachable at `/media/futbol-upscaling/comparison.html` on the requested
host. Five full-file hashes, range requests, HEAD and authentication were checked.

## Authorized product delivery

Publish the already generated Lanczos, Real-ESRGAN compact and x2plus comparison
clips, plus the aligned still comparison, through `https://192.168.1.99:8870/`.
No new inference, model download, full-match upload or replacement source is
needed. Retain source files and hashes. A self-contained comparison HTML page
with relative media references is prepared beside the external pilot artifacts.

## Host constraints discovered before implementation

The supplied service is `nexo.file_browser` in the Nexo repository, not a Futbol
application. Its existing HTTP interface is read-only; mutation verbs are
rejected. Files previews have a MIME allowlist without MP4 and a restrictive CSP
without video permission. Futbol is not registered among the current file roots.
The GoAccess report catalog is not a general media-upload interface.

Therefore a file upload alone cannot fulfill this delivery. Do not disguise MP4
as an allowed format, embed videos to evade size/CSP limits, bypass authentication,
use symlinks to escape allowed roots, or open another public port. Nexo owns the
viewer integration; Futbol owns the existing clips, descriptions and provenance.
Prepare a bounded integration request before changing Nexo's service/config.

## Approved and implemented integration

- Keep the existing HTTPS endpoint and Basic authentication. Use the existing
  login privately for verification, never copy it into exports, Git or prompts.
- Add an explicitly registered Futbol comparison group containing only the
  generated comparison HTML, three named MP4s and `comparison.png` from
  `$FUTBOL_DATA_DIR/outputs/upscale-pilot-20261025-36058628/`.
- Keep media outside Git. The service needs a reviewed mapping for these external
  artifacts; no blanket access to the data root, models, originals or credentials.
- Serve MP4 as `video/mp4`, support bounded byte-range requests for browser
  playback/seeking, and allow only this group's media in its preview policy.
  No new model/provider, background job or general HTTP write API is needed.
- Preserve existing document/report behavior. Any required code/config changes
  and service reload belong to a separate, explicitly scoped Nexo change.

## Acceptance

One authenticated LAN link opens the page and shows all three playable 1.96 s,
2048×2048 clips with labels and the aligned still comparison. Returned media
hashes match the existing files; duration/frame/audio evidence is reused.
Unauthenticated access remains 401. Unknown files/path traversal and access to
unregistered artifacts fail. Verify full GET, range GET and browser playback;
do not claim publication from a local HTML file or an unauthenticated 401.

HTTP delivery is verified in the [delivery audit](../audits/2026-10-25-lan-comparisons.md).
Browser playback and owner quality acceptance remain pending. Reviewing these
existing artifacts requires no further GPU job.
