# FE-003 specialist review and continuation — 2026-11-22

Owner requests that @agente_coordinador continue3D work, define a specific role,
launch it with Fable and let it collect the papers needed to resolve its questions
within project constraints. Owner emphasizes the local12GiB RTX3060 can run
bounded reconstruction models and local AI for questions. This is explicit launch
authorization for one Fable specialist research/review, not for agent fan-out.

Role: .agents/roles/geometry-3d.md. Scope: existing FE-003 specification, Claude's
committed CPU MoGe2/large-model probes, view fusion/local viewer and remaining
static-versus-dynamic reconstruction uncertainty. Preserve existing dirty files.
No repeat neural inference at this stage; reuse existing NPZ/JSON evidence.

Runner: Claude CLI Fable alias, record effective model; existing included-plan auth,
no billed API keys/provider fallback. Public WebSearch/WebFetch only, no shell,
Read/Write tools, MCP, plugins or delegation. Supply minimal text context rather
than footage/point-cloud payload. All runner temporaries/logs/cache use
~/home.codex/tmp, overriding the older launcher's tmp-claude choice. No web-hosted
viewer/artifact upload. One invocation, wall bound1200seconds with coordinator
monitoring; no arbitrary paper count. Stop with explicit open questions at bound.
No automatic retry if unavailable, tool-restricted or interrupted.

Questions: real information from angular/player-motion changes; review lens/pixel/
coordinate/depth conventions, scale alignment and temporal comparability; explain
exploded players without making compactness a false observation; assess appropriate
scene/body methods under physical12GiB and actual Nexo admission, and use of an
already-installed visual language model for bounded inspection/questions.

Acceptance: primary-source bibliography mapped to decisions, concrete evidence/
regression fixtures for findings, applicable model/license/resource inventory with
unknowns explicit, and ranked smallest next steps. Effective model and tool use
recorded. No model runtime/quality claim follows solely from the review.

Checks after review: relevant CPU regressions or analysis on existing outputs only;
any implementation slice must record acceptance and agreed commands before edits.
Any later GPU inference still needs an approved Nexo profile and current resource
contract. No direct Ollama generation or large-model inference during this review.

Safety review adjustment before any model launch: automatic review rejected the
private code/artifact prompt. No specialist process started. The actual public
research invocation receives only generic camera/body/fusion questions and the
publicly stated12GiB hardware constraint, no repository paths/source/media/results.
Web tools remain the only tools. Coordinator performs code review locally against
the resulting literature. This is a safer scope, not another private-data route.

Completed: one public-question invocation, claude-fable-5-2 main response, CLI
also reported claude-haiku-5-5 usage (purpose unattributed in summary),325.324s,
50turns, exit0. Report, bibliography, source-access caveats and coordinator
adoptions are under docs/research/3d-specialist-fable-2026-11-22.md and the
adjacent specialist audit. No private code review or GPU run was performed.
