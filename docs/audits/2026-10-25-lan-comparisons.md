# LAN comparison delivery — 2026-10-25

Owner explicitly authorized MP4 integration in Nexo after the existing viewer's
limitations were identified. Nexo commit `05a2b8d` implements the scoped allowlist,
MP4 MIME/ranges, media CSP and index card. Its existing 15 file/media tests passed;
a distinct read-only gpt-6-astra review found no deployment blockers. Only
project-files.service was reloaded, active afterward. No DroneCrowd root changed.

URL: https://192.168.1.99:8870/media/futbol-upscaling/comparison.html
Actual HTTPS verification with pinned server certificate and private in-memory
existing credential: index200, five complete-file SHA-256 matches, each MP4
video/mp4/range206/HEAD200; unauthenticated401, unknown file404, POST405.
This verifies HTTP delivery, not user/device playback or acceptance of upscale
quality. The owner reported visual validation pending after publication.

The 2100-byte comparison.html was generated beside the existing external pilot
artifacts with relative video/image references and no JavaScript or external
resources. Its SHA-256 is
ce7460b3fcce676aeb52af3583afee47302ff7948c26d2c762089200b673681c.
The five-file registry is maintained in Nexo config/project-media.json; media
remains under the Futbol data root. Discovery, prepared-delivery and published
verification records stay under
~/home.codex/tmp/comparison-publish-20261025/.

The Nexo handoff/spec is docs/specs/lan-upscaling-comparisons.md. Source media,
model weights, credentials and temporary files were not committed. Playback
review remains pending; no upscale quality acceptance is claimed.
