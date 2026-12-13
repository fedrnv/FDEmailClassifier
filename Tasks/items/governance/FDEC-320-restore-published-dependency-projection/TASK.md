---
schema: fdtasks-spec/v3
id: FDEC-320
title: "Restore projection of the accepted FDEC-319 dependencies"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-13T19:11:57Z
created_by: codex
atomicity:
  outcomes: ["Restore the native 5.6 repository projection for the exact published FDEC-319 dependencies."]
  packets: ["Recognize the accepted definition identity and verify its projection and rejection boundaries."]
  independent_acceptance: false
  boundary_reason: "The accepted definition identity and its read-only dependency interpretation form one compatibility boundary."
---

# FDEC-320 - Restore projection of the accepted FDEC-319 dependencies

At published base 11575989f330d3786420d6aaa6e0aa3407777237, the native 5.6 repository
reader rejects the quoted initial dependency list of the newly published
FDEC-319 definition with Unsupported dependency list. Gate a read-only
translation on the exact accepted path, Git blob
206b7f01059c38e6b750a044db0c8a5c3955815d and canonical SHA-256
95a0bd0f4e993a61dbbfa0f672a80683402b19ad343b0cd3f8a03b757fe975fe.
Keep both dependencies in their published order.

Scope covers the developer-adoption compatibility reader under
scripts/validate_tasks, its focused local test and this item's task lifecycle
records. Keep the accepted FDEC-319 definition bytes, status and authority,
the existing restricted parser and the native 5.6 qualification boundary.
FDEC-319's separate developer-rule baseline correction, native 5.13
qualification, scheduling, product changes and hosted workflows are outside
scope. Preserve the existing FDEC-087 restart condition.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Production repository reads the accepted FDEC-319 definition | Run powershell -NoProfile -File scripts/validate_tasks/repository.ps1 and inspect the resulting record with -AsObject | Windows PowerShell and accepted main. FDEC-319 projects Planned with exactly FDEC-317 and FDEC-318 in order, and published bytes remain intact. |
| AC-02 | The exact-record exception fails closed | Run powershell -NoProfile -File scripts/validate_tasks/test-dependency-record-compatibility.ps1, the existing SDK status compatibility test, and the admission baseline command | Windows PowerShell and disposable Git fixtures. Changed, missing or unpublished known identity and other quoted dependency definitions reject. The older SDK fixture projects and native admission still rejects the AGENTS.md baseline. |

Record the source and policy identities, exact local checks, scoped diff
review, results and cleanup. This correction restores projection only.
