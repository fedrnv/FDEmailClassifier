---
schema: fdtasks-event/v3
event_id: 42417a15-b114-4c6f-932d-e23481538147
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-02T21:42:28.513Z
actor: codex
owner: codex
base_revision: "8d378721c052f0d8d3aa636bf51b48ad7babf9d7"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Windows snapshots can now be staged with an exclusive,
private, read-only handle and delete-on-close lifecycle, with staged bytes
reserved against the registry budget. Synthetic NTFS, ACL, C-runtime reading,
mutation, cleanup and budget checks passed. Evidence:
`evidence/windows-handle-snapshot-v1.md`, SHA-256
`311a8db96301610da98038272db6c2238e2b8db75a72d7538863619d35dae34b`.
The actual native loader still opens by path and cannot consume this exclusive
handle. Model authority, real numerical qualification, D003 and D004 remain open.

Next: refresh and revalidate FDEC-022 in a new task-scoped turn. Adapt its
pinned native backend to consume the protected Windows handle directly, retain
the lease through model lifetime and test against the existing random-weight
technical GGUF. Preserve current model admission and no-CUDA boundaries. The
Windows toolchain and local fixture remain available; no real-mail use,
production activation or release is claimed.
