---
schema: fdtasks-spec/v3
id: FDEC-255
title: "Recognize the owner's bounded Python work overlap"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-03T00:25:00.001Z
created_by: codex
atomicity:
  outcomes: ["Recognize the exact owner-authorized FDEC-032 software overlap in the native repository and admission entry points without relaxing closure or unrelated work."]
  packets: ["Implement and verify hash-bound compatibility for the owner decision in the native validators."]
  independent_acceptance: false
  boundary_reason: "Repository projection and admission must agree on the same limited owner decision to permit a safe task claim."
---

# FDEC-255 ? Recognize the owner's bounded Python work overlap

## Goal and source baseline

At published source `bfb6bdf85406631b82bcf6b8311ea85449f61f79`, the native
validator recognizes only the exact D003/D004 overlap and its admission
entry point separately rejects every active-development overlap and unfinished
parent dependency. The owner has now explicitly authorized FDEC-032 software
work in D005 parallel with D003/D004, as recorded in the published D005 scope
amendment. Restore native compatibility for that exact, hash-bound authority
before FDEC-032 starts. Preserve 5.6 native qualification; do not claim a
fully qualified 5.7 scheduler or edit immutable history.

## Scope and safety

Only `scripts/validate_tasks/` and this task's append-only evidence/events.
Permit the specific published D003/D004/D005 software scheduling state and
FDEC-032 claim, dispatch, resume and execute under the exact authority. Preserve
native readiness, source, rule and identity checks. All other tasks, missing or
modified authority, unrelated active Epic combinations and FDEC-032 close
remain subject to original gates. Do not waive model admission, real mail,
weights, privacy, release, actual task acceptance or independent review.

## Acceptance matrix

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | Owner decision and affected software actions. | Focused PowerShell tests exercise the production repository and admission decision entry points with bounded synthetic states. | Local checkout and synthetic non-sensitive fixture | Only the exact published owner decision permits the three-Epic projection and FDEC-032 software actions. |
| AC-02 | Missing, modified, unpublished or unrelated authority; closure and other task actions. | Focused negative and existing validator compatibility checks. | Synthetic altered identities and task/action states | Fail closed; task closure and unrelated work cannot use the exception. |
| AC-03 | Existing accepted D003/D004 projection and historical records. | Existing repository validator and compatibility checks. | Current published checkout | PASS without rewriting accepted records or changing native policy qualification. |

Record exact inputs, commands, results, policy and cleanup. After closure,
revalidate the owner decision and FDEC-032 in a fresh task-scoped turn.
