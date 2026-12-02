---
schema: fdtasks-event/v3
event_id: 12d13de4-23a5-4f4a-840a-c6a1a19867a1
task_id: FDEC-022
event_type: status-changed
created_at: 2026-12-02T09:41:31.000Z
actor: codex
base_revision: "d0d9f9d359c0f4660c5d5d37eb7d3a7a3e881121"
server_revision: null
owner: codex
---

InProgress -> InProgress. CPU and optional software-Vulkan implementation
checks passed, but native repository validation rejects seven previously
published FDEC-022 status transitions using the 5.7 status spelling. Preserve
those records and do not claim closure. Evidence:
`evidence/status-compatibility-checkpoint-v1.md`, SHA-256
`8bebc0cd8dd35a6c6084b6b613e073cb268e7815b88d027c6e02e22aa67f3bb0`.

Next: in a new task-scoped turn, publish and execute a bounded S001 Correction
for exact-event compatibility and revalidate the owner-authorized scheduling
boundary. The Windows and authorized Linux test environments are available;
no new private documents, real-model use, release or production deployment are
needed or authorized for that repair.
