---
schema: fdtasks-spec/v3
id: FDEC-353
title: "Restore FDEC-352 membership projection"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2027-01-01T20:33:45Z
created_by: codex
atomicity:
  outcomes: ["Restore the exact published FDEC-352 membership projection."]
  packets: ["Bind the accepted event and verify its projection."]
  independent_acceptance: false
  boundary_reason: "One published membership identity."
---

# FDEC-353 - Restore FDEC-352 membership projection

At 169d3c47ea676de76989fac23a315e1e15a15b5c the native 5.6 repository reader fails with Unsupported relationship amendment.
The FDEC-352 membership event at f63f231074ddb0d1bf5369884aedc1167396594d
identifies the member in work_item_id but lacks the required body prefix.
Bind the exact published event with blob c50e8cdb25c64133067f0448f73d64cba2f9407c
and SHA-256 ad3ce03e1562512025e68ddb57ce56267497e59d10eb47b29d56e0d9a5bf090d.
Limit the fix to scripts/validate_tasks/developer-adoption.ps1 and this correction.
Preserve existing grammar, historical bytes and native qualification.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Published event | Run repository.ps1 -AsObject | Exactly one S001 membership and preserved FDEC-352 claim |
| AC-02 | Identity boundary | Inspect binding and exercise altered hash | Reject modified event and preserve ordinary grammar |
