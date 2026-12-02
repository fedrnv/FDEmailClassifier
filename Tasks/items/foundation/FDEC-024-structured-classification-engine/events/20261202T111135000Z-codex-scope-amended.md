---
schema: fdtasks-event/v3
event_id: 024c0e05-d115-4124-b3bc-b0ca2f03fca1
task_id: FDEC-024
event_type: scope-amended
created_at: 2026-12-02T11:11:35.000Z
actor: codex
base_revision: "6c52c44892f1f630efefec5f2765f103c372e99c"
server_revision: null
---

Extend the directly needed implementation scope to the local inference trait,
native adapter, C++ shim and their focused tests. The current backend returns
only bytes and does not report whether generation ended naturally or stopped
at the token limit. The structured engine must distinguish these cases before
accepting JSON, matching the existing training/evaluation behavior. Preserve
the existing byte-only method for callers and make unsupported completion
metadata fail closed. No task, model, privacy, Epic or release gate is relaxed.
