---
schema: fdtasks-spec/v3
id: FDEC-339
title: "Recover chronology validation for eight accepted task events"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-20T12:39:04Z
created_by: codex
atomicity:
  outcomes: ["Validate task-record chronology with one exact append-only recovery for eight already published events."]
  packets: ["Bind the accepted publication identities and enforce the resulting chronology through the shared repository validation path."]
  independent_acceptance: false
  boundary_reason: "The validator requires the owner-authorized recovery to read the accepted ledger."
---

# FDEC-339 - Recover chronology validation for eight accepted task events

The FDEC-055 version publication checkpoint identifies eight already accepted
events whose timestamps precede their immutable definitions. Under FDTasks 5.13
trusted task-record chronology, apply the repository owner's explicit recovery
decision only to those exact event and definition paths and published Git bytes.
Preserve their publication order and effective task state. Compare retired
definitions and events by path. Retain the native 5.6 baseline and manual 5.13
qualification boundary.

Baseline 17a010b2b8d0f390a6c98777110a008311e21773. Scope is this Correction's records, its S001 membership and
first closure request, and the shared repository chronology validator under
scripts/validate_tasks with its directly affected local verification. The
published FDEC-055 checkpoint and retained allocator draft are outside the
implementation boundary.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Read the complete current ledger with exact owner recovery | Run scripts/validate_tasks/repository.ps1 and compare accepted stream identities and projected states with the baseline. | Windows PowerShell and Git. The eight published event and definition identities remain exact and their effective states and ordering persist. |
| AC-02 | Reject invalid prospective chronology or recovery identity | Run scripts/validate_tasks/test-chronology.ps1 against isolated Git fixtures, including staged candidate and accepted-base boundaries. | Windows PowerShell and Git. Bound recovery requires its exact publication sources, mode, path and raw identities. Tampering, copied exceptions, invalid dates, future dates and reversed parent or stream chronology fail. Valid successors pass. |

Use one trusted UTC clock per invocation, record the exact verification
candidate, and obtain independent review before closure.
