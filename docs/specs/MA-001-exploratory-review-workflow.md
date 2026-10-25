# MA-001: exploratory multiagent reviews

Status: reviewed exploratory workflow, 2026-10-25. Authority: U7 in
`docs/SPECIFICATIONS.md`. Astra review/dispositions:
`docs/audits/2026-10-25-sdd-review.md`; Astra and Fable both completed reviews.

## Scope and existing implementation

The user requested specs before implementation and reviews by Fable and Astra,
while leaving production infrastructure exploratory. Existing `.agents/` roles,
task templates, Agetor profiles and sequential workflows are the starting point.
Their presence does not prove that the runtime is active, isolated or validated.
Do not install or activate a new orchestration service for this review.

## First review contract

The coordinator writes UP-001, HL-001, RP-001 and this workflow, then requests
one read-only design review per requested available model. Focus on missing
requirements, acceptance, identity/score uncertainty, video timing and bounded
resource use. Pass only these specs, the workflow and relevant project rules.
Reviewers return concrete findings with spec sections and consequences; they do
not edit, run commands that produce artifacts, launch agents or process video.

`gpt-6-astra` is available in the current collaboration interface and existing
video profile. The user clarified that Fable runs through `claude` in Bash.
Claude Code 2.1.308 accepts `--model fable`; the actual review returned
`claude-fable-5-1`. Use a noninteractive, tool-disabled, nonpersistent session
with only the supplied spec context and temporary logs under the mandated root.
No Agetor profile was silently substituted. Record any unavailable future model
as pending, never as a completed review.

Run sequentially with at most two active AI agents including the coordinator.
One initial review per model; at most one follow-up for concrete unresolved
findings, with a progress/cost warning before expanding. Use no reset credits or
paid balance. Apply measured quota thresholds when available; otherwise report
that quota is unavailable. GPU inference remains a separate local command worker.

## Acceptance and next decision

- Specs exist before implementation; each implemented slice references a spec
  revision and evidence. No autonomous full design/implement/review pipeline runs.
- Review records include exact model ID, reviewed spec hashes/revision, findings,
  disposition and remaining questions. One coordinator integrates changes.
- Independent changes receive separate commits; existing work/staging remains
  preserved. Reviewers never write the Git index.
- Before any production orchestrator adoption, a separate spec must cover
  provider/model availability, isolation, permissions, ownership, handoffs,
  bounded retries, cancellation, measurement and one demonstrated dry run.

Verification for this documentation slice: inspect existing role/profile mappings,
review the explicit contracts, record actual review results and `git diff --check`.
Do not run adapter/runtime tests unless runtime configuration is changed.
