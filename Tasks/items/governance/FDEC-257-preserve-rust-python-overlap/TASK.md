---
schema: fdtasks-spec/v3
id: FDEC-257
title: "Preserve approved Rust software work during Python overlap"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-03T02:05:00.000Z
created_by: codex
atomicity:
  outcomes: ["Honor the exact existing owner approvals for D004 software work while the approved FDEC-032 Python work is active, without relaxing closure or other tasks."]
  packets: ["Implement and verify the bounded native admission compatibility decision."]
  independent_acceptance: false
  boundary_reason: "The two published scheduling decisions must be interpreted together by the same admission boundary."
---

# FDEC-257 ? Preserve approved Rust software work during Python overlap

## Goal and source baseline

At published source `414546e2e80b30df61540671fb9e931978479f02`, the native
admission check recognizes the owner's approved FDEC-032 software work but
rejects continuing the previously owner-approved D004 software work while
D005 is active. The owner authorized both D004 software in parallel with D003
and FDEC-032 software in parallel with D003/D004. Interpret these exact
published decisions together so the existing FDEC-026 owner can develop an
individual cancellation handle. Preserve the native 5.6 qualification; this
is not a generic 5.7 scheduler or new product permission.

## Scope and boundaries

Only `scripts/validate_tasks/` and this task's append-only records. Recognize
only the existing D004 software task identities FDEC-022 through FDEC-026 and
FDEC-253 for claim, dispatch, resume and execute, with exact published owner
authority and the approved active-Epic sets. Only the D004 parent dependency on
D003 may be deferred, and only for those software actions. Retain all other
dependencies, task ownership, readiness and source checks. FDEC-027/028 gates,
all task/Epic closures, other D005 tasks, model admission, real mail, trained
weights, privacy, release and independent review remain unchanged. Preserve
the existing FDEC-032-only D005 exception.

## Acceptance matrix

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | Approved D004 software actions under both current owner decisions. | Focused PowerShell tests of production admission entry points. | Local checkout and synthetic task state | Claim, dispatch, resume and execute admit the exact intended software work with all other readiness checks intact. |
| AC-02 | Missing or modified authority, unrelated task, changed active set and closure. | Focused negative native admission and identity tests. | Synthetic non-sensitive states | Explicit rejection; original closure and unrelated-work gates remain intact. |
| AC-03 | Existing Python exception and accepted history. | Existing targeted compatibility checks and repository validation. | Current checkout | FDEC-032 behavior and immutable history remain valid; no generic scheduler qualification is claimed. |

Record exact inputs, commands, results, policy and cleanup. After closure,
revalidate and resume FDEC-026 in a fresh task-scoped turn, then return to
FDEC-032. No actual model, real mail, CUDA, deployment or release is included.
