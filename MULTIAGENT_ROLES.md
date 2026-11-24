# Roles for an external orchestrator

This document is a working contract independent of Codex. The orchestrator must
load `AGENTS.md` and only the role and files needed for each task. It does not
activate agents or assume any particular integration with Agetor.

## Initial roles and models

| ID | Responsibility and deliverable | Suggested model |
| --- | --- | --- |
| `planner` | Define scope, interfaces, acceptance criteria, and small tasks. Integrate results and make atomic commits. | GPT-5.6 Sol |
| `video` | Design or review temporal segmentation, video transforms, detectors, and bounded GPU experiments. Deliver decisions and minimal test cases. | GPT-6 Astra, only when needed |
| `geometry-3d` | Research camera geometry, monocular/dynamic reconstruction and validation under bounded local resources; public-paper specialist, read-only. See `.agents/roles/geometry-3d.md`. | Fable via Claude CLI, only when explicitly authorized |
| `reconstruction-3d-review` | Critique rendered human reconstruction/scanning quality, ghosts, anatomy, support and evidence before delivery. See `.agents/roles/reconstruction-3d-review.md`. | Available inherited reviewer; explicitly requested2026-11-23, no silent model substitution |
| `implementer` | Implement a task with a clear contract: Python, video CLI, documentation, or local changes. Deliver a diff and relevant checks. | GPT-5.6 Luna; escalate to Sol if design is required |
| `reviewer` | Review the diff and acceptance criteria; report concrete defects with the file, consequence, and reproduction steps. Read-only. | GPT-5.6 Sol |
| `executor` | Run agreed commands and return the exit code, summary, and artifact paths. Do not design or modify code. | No model: scripts |

The models are an initial configuration, not a requirement. Use the identifiers
available in the orchestrator and account; never silently substitute a more
expensive model. When changing generations, compare a representative task and
keep the least expensive model that meets the acceptance criteria.

## Economical workflow

The following workflow applies only after the user explicitly requests agent
execution. Otherwise `@agente_coordinador` works alone. Configuration is not
authorization to launch subagents or Agetor tasks.

1. For small changes, use a single `implementer`; omit separate planning and
   review unless there is a concrete uncertainty.
2. For design changes, `planner` defines the contract first. Invoke `video`
   only to resolve a bounded video question.
3. Run only independent tasks in parallel. Start with at most two active AI
   agents in total, counting the coordinator if it is working.
4. Assign an exclusive set of files to each writer, or use separate worktrees.
   Do not allow concurrent writes to the Git index or the same export directory.
5. `executor` builds and checks once per relevant change. Repeated processing
   does not need AI agents. Reuse evidence for unchanged video.
6. `reviewer` participates in video, format, or interface changes. It returns
   brief findings; `planner` integrates and commits. Do not chain reviews of
   unchanged material.

## Minimum task contract

```text
ID / role / model:
Single objective:
Inputs and permitted files:
Constraints and dependencies:
Acceptance criterion:
Verification commands:
Output: brief summary, modified files, evidence, and outstanding work.
```

Do not copy the entire conversation to each agent. Pass a summary and precise
references. Stop cycles without progress and warn before expanding scope or
consumption. If the orchestrator has quota information, apply the thresholds in
`AGENTS.md`; otherwise, state that it cannot measure quota. Concurrency reduces
latency but does not guarantee savings.

## Football video contracts

Preserve original media, provenance and source timestamps. Separate ingest, analysis and viewing exports. Treat kickoff segmentation as speculative until measured against manual labels. Bound sample duration, resolution, device and output before processing. Reserve one GPU worker initially; local GPU workers do not replace hosted coding profiles.

Executor commands (use the installed project Python environment):

```sh
python3 agetor/executor.py tests
python3 agetor/executor.py doctor
python3 agetor/executor.py adapter-tests
python3 agetor/executor.py diff-check
```

Do not repeat unchanged media processing for documentation changes. Never rewrite history or publish without authorization.
