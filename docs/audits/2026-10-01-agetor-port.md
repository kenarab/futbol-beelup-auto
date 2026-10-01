# Agetor port validation — 2026-10-01

Application baseline: `e3d3544`; adapted setup validated before its first commit.
Template source: `rpolyhedra_build` at `ea2855448d568b4ec3a96e1d47e4569c65a3ec40`.
Original source file hashes are in `../specification-sources.json`.

## Checks performed in this repository

All commands exited 0. Python tests used `TMPDIR=$PWD/.venv/tmp` so temporary
files remained inside the user workspace.

- `python3 agetor/test_setup.py`: 8 tests passed (compilation, drift refusal,
  mocked profile synchronization, task identity and unstarted task contracts).
- `python3 agetor/test_export_methodology.py`: 1 test passed (committed export,
  dirty-file exclusion, source hashes and refusal to overwrite a destination).
- `python3 agetor/test_executor.py`: 2 tests passed (selected worktree imports
  and workspace-contained default Agetor state with no daemon launch).
- `bun agetor/test_pipelines.ts`: upstream grammar and routing passed for all
  3 routine and 14 design success routes; no cycles and at most two corrections.
  This used the sibling Agetor source currently installed inside `~/home.codex`.
- `git diff --check`: passed.

## Adaptation and limits

Names use `futbol-beelup`; video replaces geometry. Python checks replace the
source project's Java/OpenSCAD work. Executor imports the selected worktree's
`src` instead of relying on a potentially stale editable installation.
The default Agetor state is `~/home.codex/data/agetor`; no state was migrated or
core started. Current live profile/pipeline synchronization is unverified. An
interrupted earlier setup attempt is not evidence that the final instructions
are installed. Do not launch tasks using stale global profiles.

Model IDs preserve the source role suggestions. Account entitlement, model
execution, runtime confinement and GPU quality have not been verified here.
The configuration requires explicit user authorization to launch agents.
No live apply/verify or agent task was run during this commit preparation.
