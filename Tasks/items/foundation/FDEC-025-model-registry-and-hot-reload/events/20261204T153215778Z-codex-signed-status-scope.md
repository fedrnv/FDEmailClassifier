---
schema: fdtasks-event/v3
event_id: 3bb9e559-618c-418b-8e85-a4459df98191
task_id: FDEC-025
event_type: scope-amended
created_at: 2026-12-04T15:32:15.778Z
actor: codex
owner: codex
base_revision: "643a1138e60791947aa505b92a9d1ab263aa38bb"
server_revision: null
---

Continue the owner-approved D004 software work by authenticating bounded signed
status independently of any grant and observing status revisions in memory.
Authenticated revocation, expired and future statuses remain observable; use
still requires independently trusted freshness, exact status digest and time.
Reject rollback or equivocation within an observer. Refactor the existing
verifier to share the same strict status validation. Synthetic keys and records
only. This does not configure an issuer, survive restart, fence publication,
issue real admission, process mail, execute a trained model or authorize release.
