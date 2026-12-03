---
schema: fdtasks-spec/v3
id: FDEC-256
title: "Preserve the accepted closure proof across Git checkouts"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-03T00:34:00.000Z
created_by: codex
atomicity:
  outcomes: ["Restore validation of the exact accepted FDEC-254 closure proof across Git line-ending normalization without rewriting accepted records."]
  packets: ["Implement and verify the single hash-bound historical checkout compatibility mapping."]
  independent_acceptance: false
  boundary_reason: "The exact historical identity and its normalized checkout are one compatibility boundary."
---

# FDEC-256 ? Preserve the accepted closure proof across Git checkouts

## Goal and source baseline

At published source `0101c175e8c8996aceeca6a9ecd737fad589ccb3`, a clean Git
clone fails the native repository validator at the accepted FDEC-254 closure
proof: the immutable event binds the original mixed-line-ending raw hash while
Git stores the same content with LF line endings. Repair compatibility for
this exact published event, path and canonical content; preserve all accepted
bytes and the existing native 5.6 qualification. This interrupts blocked
FDEC-255 only to restore the prerequisite for its actual entry-point tests.

## Scope and boundaries

Only `scripts/validate_tasks/identity.ps1`, directly necessary focused tests
under `scripts/validate_tasks/`, and this task's append-only records. Recognize
the fixed historical binding only when the exact original closure event is
published and unchanged, the requested path and old digest match, and the
checkout content has the exact expected canonical hash. Do not edit the existing
identity catalog, task/event/evidence, general canonicalization behavior,
scheduling, model admission or release policy. Unknown or modified inputs fail.

## Acceptance matrix

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | Original mixed line endings and Git-normalized LF version of the exact FDEC-254 proof. | Focused PowerShell identity test and native repository validator in a fresh clone. | Original checkout and isolated clean clone | Both exact historical forms validate; complete native repository graph passes. |
| AC-02 | Modified proof, wrong path or expected digest, unpublished or altered closure event. | Focused synthetic negative test using production identity entry point. | Isolated fixture without private data | Reject each alteration and leave accepted records unchanged. |
| AC-03 | Existing identity compatibility. | Existing checkout identity focused checks or equivalent exact legacy fixtures. | Current Windows checkout | Existing legacy bindings and normal canonical behavior are preserved. |

Record exact source and policy identities, commands, results and cleanup. After
verified closure immediately resume the exact FDEC-255 checkpoint before any
new task; model, privacy, independent review and release boundaries stay open.
