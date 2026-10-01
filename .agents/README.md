# Futbol Beelup agent package

This portable package defines the five roles in `MULTIAGENT_ROLES.md`. It does
not install or activate agents and is not a vendor-specific orchestrator config.
The skill directories use the open Agent Skills format. See the
[source register](../docs/SPECIFICATIONS.md) for pinned specifications, local
decisions, and compatibility limits.
The role files and manifest are project conventions, not a universal agent
configuration schema. All manifest paths resolve from the repository root.
`schema_version: 1` names this package's local manifest format.

```text
.agents/
  manifest.json          Role, access, model, and skill mappings
  roles/                 One instruction file per role
  skills/<name>/SKILL.md  Discoverable, reusable skill instructions
  templates/task.md      Per-task handoff contract
```

To use this package, configure an orchestrator to read `manifest.json`, load
shared instructions, select one role, and load only skills relevant to the task
from that role's skill list.
Create a task contract from the template. Resolve suggested model labels to
available account identifiers before dispatch; do not silently increase cost.
A coordinator counts toward the initial maximum of two active AI agents.

Enforce access in the runner: video and reviewer are read-only; implementer
writes only assigned paths; planner coordinates integration and authorized
commits; executor is a command runner with no model. Executor may write build
and export artifacts through the exact commands in its task contract, but may
not edit source or Git state. No manifest entry grants tool permissions.
Use exclusive files or worktrees for writers and serialize Git-index and shared
export-directory operations.

| Role | Skills |
| --- | --- |
| planner | task-planning, atomic-commits |
| video | video-analysis |
| implementer | project-implementation, project-verification when relevant |
| reviewer | change-review, video-analysis when relevant |
| executor | project-verification (command-runner procedure) |

Tools that support `.agents/skills/` discovery can load these skills.
Discovery and role isolation in Agetor have not been verified. Role-specific
loading and permission enforcement require runner configuration; this package provides the instructions and mapping for
creating agents in Agetor or another orchestrator.
