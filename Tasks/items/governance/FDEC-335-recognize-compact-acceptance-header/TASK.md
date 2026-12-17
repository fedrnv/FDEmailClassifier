---
schema: fdtasks-spec/v3
id: FDEC-335
title: "Recognize the published compact acceptance header"
type: Correction
area: governance
component: acceptance-table-reader
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-17T20:30:10Z
created_by: codex
atomicity:
  outcomes: ["Preserve executable exact criterion identities for the published compact D014 task tables."]
  packets: ["Support the unambiguous compact heading and verify acceptance-reader compatibility locally."]
  independent_acceptance: false
  boundary_reason: "The reader and direct acceptance and rejection cases qualify one compatibility outcome."
---

# FDEC-335 Recognize the published compact acceptance header

The accepted FDEC-331 through FDEC-334 task specifications use the two-column
heading `ID` and `Scenario and expected result`. Repository validation passed,
but the native admission reader accepts only an `AC ID` heading and rejects
these exact immutable definitions before evaluating their criterion rows.
Recognize the explicit compact heading. Keep all existing criterion identity,
coverage, consistency and negative checks. Preserve the accepted task files.

| AC ID | Scenario and expected result |
| --- | --- |
| AC-01 | The published compact heading yields every original criterion and its exact digest. |
| AC-02 | The existing heading still works. Unrecognized or malformed headings, duplicate criteria and wrong column counts fail; the admission matrix remains exact. |

Scope is the local native acceptance reader, its focused fixture and this task's
records. No status or requirements of the affected development tasks change.
