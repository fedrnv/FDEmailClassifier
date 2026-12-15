---
schema: fdtasks-spec/v3
id: FDEC-330
title: "Recover the ledger after the malformed FDEC-051 claim submission"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-15T15:20:00Z
created_by: codex
atomicity:
  outcomes: ["Restore validation while retaining the two rejected FDEC-051 submissions as immutable evidence."]
  packets: ["Bind the repository owner's recovery decision and check exact-history rejection and ordinary replay."]
  independent_acceptance: false
  boundary_reason: "The decision and projection must agree on both rejected files."
---

# FDEC-330 - Recover the ledger after the malformed FDEC-051 claim submission

The repository validator rejects the FDEC-051 submission published at
1187c62ab0d0601c15d2f6484bbde299ca4fa92f. In both new event files the
event ID, event type and closing delimiter occupy the same line. Preserve
both files at their existing paths and bind the repository owner's explicit
append-only recovery decision to their exact identities. Treat the submissions
as rejected input without a readiness decision or ownership transition.

Limit the change to the repository projection, local focused verification
and this Correction's governance records. Keep FDTasks 5.13 adoption and native
qualification unchanged. FDEC-051 remains eligible for fresh normal admission
after recovery, subject to its ordinary prerequisites. FDEC-050's blocked
handoff, workspace and release permissions remain outside this Correction.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Recover the exact two rejected submissions | Run scripts/validate_tasks/repository.ps1 and compare its task projection against the pre-submission Git base. | Windows PowerShell, isolated Git checkout. Original event bytes and Git history persist, FDEC-051 projects Planned, and other existing task states, relationships and closures are preserved. |
| AC-02 | Reject invalid or unsupported recovery inputs | Run the standard repository validator on focused mutations and a correctly formatted test claim in a disposable candidate. | Windows PowerShell and Git. Missing or altered authority, changed original bytes or declared identities, and copied or independently malformed events fail. Fresh, properly formed events use normal projection. |

Capture exact verification identities and obtain independent objective review
before claiming objective acceptance.
