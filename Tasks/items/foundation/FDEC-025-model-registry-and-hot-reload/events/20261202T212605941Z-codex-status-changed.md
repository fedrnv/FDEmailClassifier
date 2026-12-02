---
schema: fdtasks-event/v3
event_id: b21880e7-c0e7-476c-8c0a-c84a2cbfc7c3
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-02T21:26:05.941Z
actor: codex
owner: codex
base_revision: "be30baf453be3b74328b903e15395e1de86cb03c"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. The selected registry now derives component identities
and lengths from the original evaluated manifest, verifies the selected route,
and checks immutable snapshots before activation. Synthetic tests and the
original manifest/contract format check passed. Evidence:
`evidence/evaluated-manifest-binding-v1.md`, SHA-256
`5626e51b7e26e4d4e302f57ff4256efcb68119fdec5c8d810283a70d3ad12782`.
The component does not validate HMAC or current rights and cannot issue an
inference token. D003, D004, model authority, actual numerical qualification
and release remain open.

Next: in a new task-scoped turn refresh and revalidate FDEC-025, then assess
whether the verified Windows snapshot can be handed to the native engine while
remaining immutable and safely managed for its lifetime. Use synthetic files,
preserve the existing private workspace and never equate snapshot integrity with
model admission. The Windows toolchain and local build cache remain available.
