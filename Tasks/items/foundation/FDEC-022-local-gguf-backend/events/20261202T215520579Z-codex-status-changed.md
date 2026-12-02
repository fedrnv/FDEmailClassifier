---
schema: fdtasks-event/v3
event_id: 8fdbb92d-7b56-4bd1-a6c3-0cbe001f14e8
task_id: FDEC-022
event_type: status-changed
created_at: 2026-12-02T21:55:20.579Z
actor: codex
owner: codex
base_revision: "a2cfc20470033c7ef3b2c7e240c425ea41f5832e"
server_revision: null
task_sha256: "646b7e98b2ec61016b311754326f835b9d1e0880d1ca143c6d86f6e61b99b7ec"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Protected Windows snapshots can now be loaded by the
native CPU backend while their exclusive lease and budget remain held. Both the
protected-handle and original path loaders passed on the random-weight technical
fixture. Evidence: `evidence/windows-native-handle-v1.md`, SHA-256
`eaed307e8db93d957fab3266e0ec36360bd8d9592fc5d8aa1644651138657dee`.
Formal closure remains gated by the D003 prerequisite and actual-model admission;
no production model, real mail or CUDA was used.

In a new task-scoped turn, refresh project state and evaluate whether FDEC-025 can
prepare the three manifest-bound model snapshots as a bounded all-or-nothing
Windows bundle, retaining the existing admission boundary.
