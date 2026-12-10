# Project instructions

## User workspace boundary and communication

- Keep project work and data within `/home/alephbet/home.agents`. Do not inspect or modify paths outside that boundary without explicit user authorization for the specific action.
- The configured data root is `/home/alephbet/home.agents/data/futbol-data`; load it from the ignored `.env`. The old `~/futbol-data` directory was moved, not retained as a symlink.
- `~/home.codex` is a symlink to `~/home.agents` (owner instruction 2026-12-10: use the home.agents path). Older documents that cite home.codex refer to the same files.
- Refer to the coordinator as `@agente_coordinador` in user-facing communication. Tool-internal agent identifiers are not filesystem paths and must not be presented as working directories.
- Work without subagents by default. Launch subagents or orchestrated AI tasks only when the user explicitly requests their execution; configuring roles and pipelines is not launch authorization.
- These instructions do not expand the runtime sandbox. Explain any required permission request and its exact scope; do not silently broaden access or launch agents in other projects.

## Video archiving and local GPU

- Preserve original media, part order, source metadata and hashes. Store video, models and derived artifacts under configured external storage; never commit media, credentials or `.env`.
- After every download, check parts against the playlist and source timestamps for continuity. Tell the owner about any missing part or gap at once, in the same turn and as the first item, and retry while the source is alive: Beelup sources disappear and cannot be recovered later.
- Preserve explicit CLI paths and device choices. Separate ingest, analysis and viewing exports.
- Kickoff detection remains speculative until a bounded pilot measures accuracy, runtime and memory against manual timestamps. Label previous-match end, warm-up and target kickoff separately.
- Use the local GPU through reproducible command workers; start with one GPU worker and reserve output paths. GPU inference is separate from hosted coding model profiles.
- Minimize repeated calls and unchanged checks. Never silently substitute model IDs or increase model cost.

## Local viewers · 19/11/2026

Owner rule: viewers, reports and previews for this project stay local. Do not
publish them on claude.ai (artifacts) or any hosted page. Build self-contained
files or 127.0.0.1 services; vendor or inline pinned libraries instead of loading
them from a CDN at view time. Publication to Nexo's portal goes through Nexo.

## Specification-driven development

- Convert requested behavior into a bounded specification under `docs/specs/`
  before implementing it. Follow `docs/specs/README.md`; cite source requirements,
  acceptance criteria, exact checks and experimental limits.
- Record proportional review and decisions before marking a slice ready. Specs
  do not introduce an additional approval gate for already authorized work.
- Launch independent reviewers only when explicitly authorized by the user;
  resolve exact model IDs and report unavailable reviewers without substitution.
- Keep product score/identity claims separate from model candidates. Record
  source-time mappings and manual review evidence for video claims.

## Atomic commits

- Make atomic commits: each commit must contain one coherent, independently
  reviewable change with a clear purpose.
- Keep model imports, application changes, tests for those changes, documentation,
  and unrelated fixes scoped appropriately. Include tests and documentation with
  the implementation they explain; separate independent work into its own commits.
- Keep each commit buildable and run checks appropriate to its scope before
  committing. Do not commit incomplete or unrelated work just to clean the tree.
- Stage explicit paths or hunks. Inspect the staged diff before committing, and
  preserve unrelated user changes and staging.
- Use a descriptive commit message that states the concrete change.
- Do not rewrite existing commits unless the user explicitly requests it.

## Quota management and productivity

- Before a multi-stage task, check the available quota if a tool exists for that
  purpose. During sustained work, check again after each substantial stage or
  before another research, generation, or verification cycle; avoid repeated
  checks without intervening work.
- Warn before continuing when calls, prompts, retries, or checks accumulate with
  little useful progress. Briefly explain what was accomplished, what remains,
  and a lower-consumption alternative. Do not wait until the quota runs out.
- When 50% or less of a quota window remains, stop work, report the percentage
  and the corresponding window, and ask whether to continue or leave it for
  another time. Stop again when 25% or less remains. Apply this to the five-hour
  and weekly windows, when available. If a task starts below a threshold without
  explicit authorization to continue in that state, warn and stop before
  substantial work.
- Wait for an explicit response before resuming after each threshold. Approval
  to continue at 50% does not authorize silently crossing the 25% threshold.
  Do not repeat the same stop if the user has already authorized continuing at
  that threshold and in that window.
- Perform these checks between operations: do not promise an exact real-time
  alarm or an automatic system block. If quota cannot be checked, say so and do
  not invent percentages, remaining tokens, or conversions between tokens and
  quota.
- Do not present token estimates as reliable budgets for total consumption.
  Prioritize the user's deadline, concrete changes, and a usable version; avoid
  repeating audits or reviewing unchanged material again.
- Do not use reset credits or purchase balance without specific explicit
  authorization.

## Auditable specifications and decisions

- Document every source used as a specification in `docs/SPECIFICATIONS.md`.
  Record its authority, relevant section, revision or retrieval date, and the
  requirement it supports; pin immutable revisions or hashes when available.
- Distinguish external standards, project requirements, implementation evidence,
  and local design decisions. Mark unverified compatibility and deviations.
- Trace configuration and implementation decisions to those sources. Record
  validation commands, results, input revisions, and limitations in task or audit
  evidence; passing a structural check does not prove runtime behavior.
- Update affected source mappings with changes and reuse unchanged evidence.
  Keep machine configuration and its audit documentation in English.

## Escritura a disco con buffer · 10/11/2026

Regla común del autor, difundida por Metodología (Nexo). Antes de lanzar una campaña,
entrenamiento, registro o colector que escriba a disco, aplicar la skill
`escritura-disco` (`~/home.agents/claude/skills/escritura-disco/SKILL.md`; Codex la
tiene en `~/.codex/skills/`). Buffer y volcado cada 1 a 5 s y al cerrar; nada de
`flush`, `open` ni `fsync` por fila; pocos archivos por proceso o bloque, con la
reanudación por bloque completo. Medir `write_bytes` y `syscw` en `/proc/<pid>/io`
con el piloto y no mover el problema a `/tmp`. El buffer baja las llamadas al sistema;
el desgaste del SSD baja escribiendo menos bytes. Contexto:
`~/home.agents/git/metodologia-ia/specs/disco-peres/spec.md`.
