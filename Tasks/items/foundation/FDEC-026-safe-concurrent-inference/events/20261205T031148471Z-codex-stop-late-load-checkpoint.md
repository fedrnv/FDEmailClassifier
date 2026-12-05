---
schema: fdtasks-event/v3
event_id: 5ae97f9c-82e4-4c07-99f1-8720fa096ac8
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-05T03:11:48.471Z
actor: codex
owner: codex
base_revision: "2b6701df690b8c8d7d9050a837240d14f07b4a79"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Published cooperative stop between selected CPU model
loads in 2b6701df690b8c8d7d9050a837240d14f07b4a79. Evidence `evidence/stop-late-load-v1.md`, SHA-256
`427f5443bdb61d08a46b34fd173cf6af3263b17f60b69158ef79be2b2ef933ee`. The focused Windows and Linux
native tests and ordinary regression tests passed; the check/call race and
inability to interrupt an active native load remain explicit limitations.
FDEC-026 closure remains outside the approved D004 software overlap while its
D003 dependency is open. Model admission and FDFiles integration remain open.

In a new task-scoped turn refresh both repositories. Prioritize a concrete
implementation of the missing trusted bridge from the retained protected
selected-model bundle to the worker and Python/FDFiles, with host-owned issuer,
current status and rollback handling. Revalidate exact allowed paths, published
ownership and existing owner exceptions before editing. Do not equate synthetic
signatures or caller-provided metadata with trusted authority, fabricate legal
approval, test CUDA, activate real mail before applicable gates, or claim release.
Preserve private data, unrelated work and previously rejected cleanup targets.
