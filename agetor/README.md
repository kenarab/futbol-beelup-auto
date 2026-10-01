# Futbol Beelup through Agetor

Explicit CLI adapter, copied and adapted from sibling rpolyhedra_build. It does not auto-discover config or start agents. Profiles embed shared rules, one role and skills with hashes. Account model execution is unverified: IDs retain source contracts and are never silently substituted.

| Role | Model | Effort | Mode |
| --- | --- | --- | --- |
| planner | gpt-5.6-sol | medium | auto |
| video | gpt-6-astra | high | ask |
| implementer | gpt-5.6-luna | low | auto |
| reviewer | gpt-5.6-sol | medium | ask |

Executor runs scripts without a model. Verify pipeline steps use implementer only to dispatch checks and therefore consume a model call. `ask` is intended read-only. The source audit found `auto` may become danger-full-access for linked-worktree Git writes: do not assume filesystem confinement. Destination runtime permissions remain untested. Coordinator enforces two active agents and exclusive files/GPU/output ownership.

```sh
python3 agetor/test_setup.py
python3 agetor/test_export_methodology.py
bun agetor/test_pipelines.ts
python3 agetor/setup.py plan
python3 agetor/setup.py apply
python3 agetor/setup.py verify
python3 agetor/pipelines.py plan
python3 agetor/pipelines.py apply
python3 agetor/pipelines.py verify
```

Wrapper discovers `agetor` on PATH or sibling source plus Bun. Override `AGETOR_BIN`, or `AGETOR_SOURCE`/`AGETOR_BUN`, and `AGETOR_DATA_DIR` as needed. Default state is `~/home.codex/data/agetor`; `--no-daemon` prevents accidental startup. Do not copy credentials/databases. `apply` creates missing profiles and refuses drift; review before `apply --update`. Pipeline drift requires a new versioned name, preserving existing runs.

`futbol-beelup-routine-v1`: Implement → Verify → Ready (maximum 7 steps). `futbol-beelup-design-v1`: Plan → optional Video → Implement → Verify → Review → Ready (maximum 12). Two numbered corrections then blocked; no cycles/fan-out. Manual Retry/Advance overrides are operator actions outside these bounds. Ready commits only when the original task authorizes local commits; no step publishes.

Task creation requires committed clean HEAD and matching live profiles/pipelines. Write a concrete contract from `.agents/templates/task.md`:

```sh
python3 agetor/pipelines.py task --workflow design --title 'Bounded kickoff pilot' --prompt-file /tmp/task.md
python3 agetor/cli.py show TASK_ID --json
python3 agetor/setup.py verify
python3 agetor/pipelines.py verify
# Only when launch is explicitly authorized:
python3 agetor/cli.py start TASK_ID
```

Profiles/pipelines snapshot at first run; reverify before launching queued tasks. Use `setup.py task --role implementer` for individual tasks. `agetor commit` may ask to push: use a scoped integration task for local commits instead.

Use `.venv/bin/python agetor/executor.py tests`, `doctor`, `adapter-tests`, `export-tests`, `pipeline-tests` or `diff-check`; select worktree with `--workdir`. Full GPU experiments need their own bounded task contract. See [sources](../docs/SPECIFICATIONS.md), [audit](../docs/audits/2026-10-01-agetor-port.md) and [porting](methodology/PORTING.md).

The data-directory default was changed to respect the user workspace boundary.
No core is started or state migrated by this configuration. An existing instance
must be configured within that boundary before live apply/verify. Do not use an
older globally installed profile as evidence that current instructions are synced.
