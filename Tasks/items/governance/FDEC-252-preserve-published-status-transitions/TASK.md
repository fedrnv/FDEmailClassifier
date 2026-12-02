---
schema: fdtasks-spec/v3
id: FDEC-252
title: "Preserve published status transition compatibility"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-02T09:43:26.000Z
created_by: codex
atomicity:
  outcomes: ["Restore validation of seven exact published FDEC-022 status events without rewriting accepted history."]
  packets: ["Add hash-bound read-only interpretation and verify accepted and rejected event identities."]
  independent_acceptance: false
  boundary_reason: "The accepted event identities and their in-memory interpretation form one compatibility boundary."
---

# FDEC-252 — Preserve published status transition compatibility

## Goal and source baseline

Restore the existing native repository validator for the seven published
FDEC-022 events documented in its
`evidence/status-compatibility-checkpoint-v1.md`. The validator currently
rejects their 5.7 `In Progress` spelling as an ambiguous transition. The
published base is `47024eea20709d7f6a1b73f36c71b7a55dd533d7`; developer policy
5.7 SHA-256 is `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

## Scope and compatibility

Only `scripts/validate_tasks/` and this task's append-only records may change.
Recognize the exact existing event paths and canonical hashes in memory, retain
all accepted bytes, and reject tampered or unrecognized event forms. Keep the
validator's existing lifecycle qualification; no normative successor, general
5.7 scheduler activation, relaxed dependency, owner exception interpretation,
product, workflow or release change is included. This process correction
interrupts FDEC-022 under its published checkpoint and returns to that exact
task after completion or bounded stop.

## Failure and recovery

Fail closed on changed known records, unknown transition formats or malformed
events. Do not edit historical records or force a competing claim. Any other
validator or admission defect discovered remains a separate qualified boundary.

## Readiness, impact and acceptance matrix

| AC ID | Observable criterion | Test level/scenario | Trusted command or steps | Fixture/environment | Expected result |
| --- | --- | --- | --- | --- | --- |
| AC-01 | The repository validator interprets the seven exact accepted events and projects FDEC-022 correctly. | Focused local acceptance | Run repository validation and inspect the FDEC-022 projection on the exact candidate. | Published local ledger | PASS with FDEC-022 InProgress and unchanged history. |
| AC-02 | Altered known records and unrecognized status forms do not acquire compatibility. | Negative/boundary | Run the task's focused compatibility test. | Synthetic altered identities and event forms | Explicit rejection; ordinary legacy interpretation remains intact. |

Record exact source and policy identities, commands, results, cleanup and the
limits of validation. No product release or real-data use follows from this
correction.
