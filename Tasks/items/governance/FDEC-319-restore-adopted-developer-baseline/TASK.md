---
schema: fdtasks-spec/v3
id: FDEC-319
title: "Restore the native baseline read for the adopted developer rules"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: ["FDEC-317", "FDEC-318"]
created_at: 2026-12-13T19:07:58Z
created_by: codex
atomicity:
  outcomes: ["Restore the existing native 5.6 baseline read for the exact published FDEC-317 developer-rule revisions."]
  packets: ["Recognize the exact old and accepted rule identities and verify the existing admission entry point."]
  independent_acceptance: false
  boundary_reason: "The linked developer sources and their existing baseline inventory entries form one identity check."
---

# FDEC-319 - Restore the native baseline read for the adopted developer rules

At published base a57347086701027a0ac7905324a5d2f4360e362a the native
5.6 admission baseline command rejects AGENTS.md after FDEC-317
revised the manual developer entry points. FDEC-318 restored repository
projection. The separate admission baseline check still has only the prior
developer-rule identities. Extend exact published identity compatibility
for the existing native 5.6 check.

Scope covers the developer-adoption compatibility and admission readers
under scripts/validate_tasks, directly affected compatibility checks and
fixtures, and this item's events, evidence and first closure request.
Keep the historical 5.6 pins, compatibility fixtures and accepted records.
Keep the 5.13 developer policy, repository rule documents, enrollment,
qualification, scheduler and task admission authority outside this change.
If another prerequisite blocks the baseline read, record its diagnostic
and stop at the boundary. Keep the existing FDEC-087 restart condition.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Production baseline reads the exact adopted developer sources | Run powershell -NoProfile -File scripts/validate_tasks/admission.ps1 | Windows PowerShell, accepted Git main. The existing immutable baseline read passes for the published rule identities. |
| AC-02 | Exact compatibility fails closed and preserves previous behavior | Run powershell -NoProfile -File scripts/validate_tasks/check-adoption.ps1 in the current checkout | Windows PowerShell and owned Git fixtures. Changed, missing, redirected and unpublished adopted sources reject, historical supported identities remain readable, and task readiness remains required. |

The policy versions and lifecycle history remain as recorded by FDEC-317.
Record exact identities, local commands, evidence, cleanup and focused review.
