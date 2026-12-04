---
schema: fdtasks-event/v3
event_id: 70567492-05dc-463a-bc07-1718ec8161fa
task_id: FDEC-032
event_type: status-changed
created_at: 2026-12-04T09:58:40.088Z
actor: codex
owner: codex
base_revision: "347ac4e070131f7f4aefbdf8ea2b3388f6fb75ed"
server_revision: null
task_sha256: "b0761c52cfed383940ed88f0ea1866b66d967e077a242439b31da6e394f68cce"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. The test-only Python wheel now wraps the fixed-input
selected Rust worker through NativeRequest. Synthetic result and active
cancellation passed; the normal wheel excludes the fixture. Evidence:
`evidence/selected-runtime-python-fixture-v1.md`, SHA-256 `1cf4e8922d6e90d51dc3613cb9641a31fa01a862059a198a7c06c228a3aaa22e`.
Actual-model admission and qualification, FDFiles activation and closure remain
open. No trained model, real mail, CUDA or release was used.

Next in a new task-scoped turn: refresh FDFiles, revalidate the existing D084
ownership and scope, and exercise this fixed-input handle through its queue and
supervisor with matching synthetic fixtures and no activation. Preserve the
separate real-model, rights and release boundaries.
