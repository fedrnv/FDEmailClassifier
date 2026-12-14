---
schema: fdtasks-spec/v3
id: FDEC-326
title: "Restore the published FDEC-093 dependency event"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-14T12:19:13Z
created_by: codex
atomicity:
  outcomes: ["Restore validation and replay of the exact published FDEC-093 dependency event."]
  packets: ["Bind the accepted event and verify its current and historical dependency projection."]
  independent_acceptance: false
  boundary_reason: "Current and historical replay must agree on one accepted relationship identity."
---

# FDEC-326 - Restore the published FDEC-093 dependency event

At main 5c89dd687794966bb3c4d404fd8f8e1d2befb4dc the native 5.6 repository reader fails with Unsupported
relationship amendment. The accepted FDEC-093 event
Tasks/items/quality/FDEC-093-targeted-integration-gate/events/20261214T120753Z-fdec325-dependency-added.md
starts with Add dependency FDEC-325. Recover the intended FDEC-093 to FDEC-325
edge through the repository's exact accepted-record compatibility mechanism.
Bind first publication 540eecd723eaff1ed4acae9ce86e02834ad70ac7, exact path,
event UUID 531f558f-851f-4a31-bde8-9de4e2596b76, blob
8cfcfb52c580a270dfebce4ec6a8a788e8e6a1c6 and canonical SHA-256
b079c424bed66ea754b2fa1e71821d1c7c515d80c32a7fca38b666ee50df158b.

Bound changes to the task relationship reader, its Epic snapshot consumer,
focused local fixture, and this item's lifecycle records. Preserve the
authored event and accepted history byte-for-byte, the restricted relationship
grammar, and the 5.13 adoption and native qualification boundaries.
The interruption checkpoint preserves FDEC-325's ownership, work and restart
condition. Product, release and hosted workflows are outside scope.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Current and historical replay of the accepted event | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 and scripts/validate_tasks/test-relationship-event-compatibility.ps1 | Windows PowerShell, isolated exact Git candidate followed by published readback. The unchanged FDEC-093 event contributes exactly one FDEC-325 dependency from its own timestamp, and FDEC-325 remains InProgress. |
| AC-02 | Unsupported event and immutable baseline failures | powershell -NoProfile -File scripts/validate_tasks/test-relationship-event-compatibility.ps1 and scripts/validate_tasks/test-dependency-record-compatibility.ps1 | Windows PowerShell and disposable Git fixture. Missing, tampered, copied, unpublished or otherwise malformed events reject. Ordinary relationship projection passes. |

Capture repository and policy identities, exact checks, scoped diff and
fixture cleanup before verified closure and first item version request.
