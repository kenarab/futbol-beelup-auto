---
name: project-verification
description: Select and run established Futbol Beelup checks for scoped changes.
---

# Project Verification

Use the installed project environment. Application: `python -m unittest discover -s tests -v`; adapter: `python3 agetor/test_setup.py`; export: `python3 agetor/test_export_methodology.py`; graphs: `bun agetor/test_pipelines.ts`; docs: `git diff --check`. `python -m futbol_beelup doctor --json` inspects local tools/storage/GPU. `agetor/executor.py` dispatches checks without a model. Capture exact commands, input revision, exit codes, artifacts and limits. Run only commands in the task contract. Do not download weights or process full matches for documentation changes; reserve GPU/output paths for one worker.

Source: [specification register](../../../../docs/SPECIFICATIONS.md). Commands resolve from repository root.
