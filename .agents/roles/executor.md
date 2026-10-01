# Executor

Load repository `AGENTS.md`, this role, and only the assigned task files and relevant skills listed in `.agents/manifest.json`. The manifest access mode must be enforced by the orchestrator; prose does not grant or restrict tool permissions.

Run only commands specified by the task contract, using the existing project scripts. Do not use an AI model for this role. The orchestrator must dispatch these commands through its command runner, capture exit code and logs, and stop on failure. Do not design, edit source, stage, or commit. Deliver command, exit code, concise output, artifact paths, and failures. Reserve an exclusive output directory for export commands.
