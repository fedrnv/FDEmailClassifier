---
schema: fdtasks-spec/v3
id: FDEC-261
title: "Preserve D003 work under the approved Epic overlap"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-04T21:50:00Z
created_by: codex
atomicity:
  outcomes: ["Preserve ordinary D003 task admission when the exact owner-approved D004 and FDEC-032 work overlaps it."]
  packets: ["Correct and verify the existing native 5.6 admission decision against the exact published overlap authority."]
  independent_acceptance: false
  boundary_reason: "The active-set decision and its dependency and closure boundaries are one native admission contract."
---

# FDEC-261 — Preserve D003 work under the approved Epic overlap

At published base `dabcf8ed4e2aed1843198fdac4009a28e51b182a`, the native 5.6
claim entry point rejected FDEC-260 solely because an additional development
Epic was active, despite the owner's hash-bound D004 and FDEC-032 scheduling
decisions explicitly retaining D003. FDEC-257 already permits selected D004
software actions in the same state but does not permit the original Epic's
ordinary task actions. The project still requires the actual native admission
entry point; manual 5.7 adoption does not bypass it or qualify a new scheduler.

Correct this asymmetry for D003 task admission under exactly the owner-approved
D003/D004 and D003/D004/D005 active sets and the existing verified owner-event
identities. Keep D003 and task dependencies, task owner, readiness, verification,
real-model, privacy, release and independent-review gates unchanged. Permit a
D003 task's normal close only when all existing closure evidence and dependency
checks pass. Do not waive D003 dependencies, authorize an Epic close, expand the
FDEC-032/D004 software exceptions, permit their premature close, or admit any
other active set, task parent or production model/mail action. No normative
FDTasks version or accepted history is changed.

Allowed implementation paths: `scripts/validate_tasks/` and this task's
append-only records and first-closure version request. Run all validation locally.

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | D003 task admission under the exact approved active sets. | Exercise actual native claim, dispatch, resume, execute and close entry points. | Isolated local clone, public records and synthetic readiness | D003 scheduling no longer falsely blocks the task; normal dependencies and close evidence remain required. |
| AC-02 | Missing or modified owner authority, extra active Epic, wrong parent, failed dependency or missing closure proof. | Exercise helper and actual admission negative cases. | Isolated synthetic states; no private data | Reject each invalid case without weakening other gates. |
| AC-03 | Existing D004 and FDEC-032 compatibility and history. | Run directly affected prior overlap tests and repository projection. | Local published owner records | Existing allowed software actions continue and forbidden closures remain rejected. |

The interrupted FDEC-260 checkpoint is this task's `evidence/preemption-v1.md`.
After closure or bounded stop, immediately revalidate and resume that exact
task in a fresh turn. No real mail, trained weights, CUDA, actual admission,
deployment or release is included.
