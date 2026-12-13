---
schema: fdtasks-spec/v3
id: FDEC-321
title: "Restore validation of the published FDEC-021 first request"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-13T22:13:04Z
created_by: codex
atomicity:
  outcomes: ["Restore the native repository read of the exact published FDEC-021 first request."]
  packets: ["Authenticate the historical request and first closure and test its two immutable references."]
  independent_acceptance: false
  boundary_reason: "Both references belong to one immutable first request and must pass validation together."
---

# FDEC-321 - Restore validation of the published FDEC-021 first request

At published base d6ca75274bb232cffe4938e6fec03f48ff3f88e5, the native repository
reader rejects FDEC-021 with Missing or escaping verification reference.
Its immutable first request names the exact D003 independent R001 RESULT.md
and its first Done closure proof. The result is bound by the proof and the
proof itself is bound by the Done event.

Scope covers the repository validator, its directly related helper and focused
test under scripts/validate_tasks, and this item's task lifecycle records.
Authenticate only the published request, first Done event and proof, and exact
accepted result through ancestry, Git blobs and SHA-256. Retain the ordinary
validation for other requests and retain evidence bytes. Native 5.13
qualification, D003 membership, gate-specific proof bundles, version
allocation, product changes and hosted workflows are outside scope.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Read the published first request | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | Windows PowerShell and accepted main. FDEC-021 projects Done with its original first request and proof/result bytes intact. |
| AC-02 | Reject tampered, unpublished and unrelated references | powershell -NoProfile -File scripts/validate_tasks/test-review-request-compatibility.ps1 | Windows PowerShell and disposable Git fixture. Known identities fail closed on tampering or unpublished copies. Ordinary requests cannot borrow the external result or reference their own proof without verification. |

Record exact source and policy identities, checks, results, scoped diff review
and fixture cleanup.
