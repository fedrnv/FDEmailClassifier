---
schema: fdtasks-event/v3
event_id: 2cb1ed99-af08-45ce-846d-3d795019e459
task_id: FDEC-022
event_type: status-changed
created_at: 2026-12-02T10:17:42.000Z
actor: codex
base_revision: "513af051f3b3e7e4348e96ca86daa9f80928f9ac"
server_revision: null
owner: codex
---

InProgress -> Blocked. The owner-directed software implementation has been
resumed after FDEC-252 and the CPU backend now passes a synthetic Linux sealed
descriptor handoff check. Evidence: `evidence/linux-sealed-descriptor-v1.md`,
SHA-256 `2126e934bfca9a69055f4d41d3364eabda2603375de4b0e2f52eaee24a21536b`.

Formal closure remains gated by the current native admission requirement that
the parent Epic's D003 prerequisite be Done; repository projection reports
D003 Active. The owner's exception permits parallel software implementation,
not D004 or release closure. Do not treat this task-level gate as a stop to
independent software work. In the next task-scoped turn, revalidate and claim
FDEC-025 to implement the local registry with synthetic inputs. Resume this
task's formal closure after D003 and the applicable admission gates are met.
Windows and the authorized Linux test environment remain available; no new
private documents, real-model use, release or production deployment are needed
for the registry development.
