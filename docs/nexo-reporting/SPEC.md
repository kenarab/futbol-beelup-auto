# Nexo reporting — project news and questions

Status: proposed specification; high-priority owner request, 2026-10-19.
This document prepares integration. Producer implementation and activation are pending.

## Goal and local sources

Report important developments and explicit questions from direct Codex/Claude
work and authorized local processes to Nexo. Nexo will send a brief digest every
20 minutes only when relevant news exists; details must work inside Telegram,
including away from the local network.

Stable project ID: `futbol-beelup-auto`. Proposed integration owner: the repository coordinator
assigned by the user; record actual tool/model when implementing.

Candidate facts and sources: Verified video-ingest/analysis milestones, stopped workers and explicit coordinator decisions with reproducibility evidence.

Local references for adapter selection: AGENTS.md; docs/SPECIFICATIONS.md; authorized worker receipts.
These are candidate inputs, not evidence of an already connected producer.

## Requirements

- NPR-01: emit `nexo.project-update/1` events with durable identity, timestamp,
  project/work IDs, type, short summary, impact, evidence and next step. Canonical
  contract: `metodologia-ia/specs/telegram-project-updates/project-contract.md`.
- NPR-02: use a private, Git-ignored local outbox with one atomically published
  JSON per event and a per-producer sequence. Nexo may read only the registered
  outbox. Replays, crashes and concurrent producers must not duplicate facts.
- NPR-03: emit verified milestones, material results, blockers and recoveries.
  Edits, commits, routine tests and heartbeats alone are not important news.
- NPR-04: emit explicit questions when they arise, with ID/revision, context,
  options, owner, expiry and response target; do not wait for a commit or digest.
  Native permissions retain their provider's adapter and policy.
- NPR-05: accept a versioned response through a bounded interface; distinguish
  recorded/received/applied, reject stale revisions and never promise to wake a
  disconnected session. Do not offer action buttons without a functioning target.
- NPR-06: declare coverage of direct sessions, workers and worktrees without
  transcript ingestion. Preserve the queue during Nexo downtime; expose stale or
  inactive sources rather than asserting that nothing happened.
- NPR-07: explicitly prepare Telegram-safe summary/detail fields. Detail queries
  inside the chat never run project tasks. No media, personal player data, credentials or automatic GPU campaign launches. Separate speculative detection from manually validated results.
- NPR-08: loading this SPEC initiates no additional model invocation, purchase,
  installation, service, domain process or permission change.

## Plan and acceptance

1. Select the exact producer and ignored outbox; verify bounded read access and
   establish a baseline that prevents historical replay. Register subscription.
2. Publish on meaningful stage completion and immediately on explicit questions;
   use heartbeat only for active processes. Coordinators explicitly publish when
   no native hook exists; native-hook availability must not be assumed.
3. Fixtures: one verified milestone produces one event; heartbeat/commit alone
   produce no achievement; a question gets an immediate card and one valid reply.
4. Test crash/replay/partial publication, concurrent writers, path escape,
   symlink and secret handling; preserve work/queue and reject invalid input.
5. Verify detail away from the LAN, user-confirmed phone receipt and producer
   acknowledgement. Record command, revision, evidence and a distinct review
   before claiming implementation. A loaded specification does not pass these tests.

## Delivery limits

Documentation only. No domain code, campaigns or bot configuration changed.
Local SDD, budget, review and atomic-commit rules remain effective. Codex performed
documentation self-checks; no independent review is claimed. Central inventory
`metodologia-ia/specs/telegram-project-updates/projects.json` tracks preparation,
local installation, implementation, connection and phone verification separately.
