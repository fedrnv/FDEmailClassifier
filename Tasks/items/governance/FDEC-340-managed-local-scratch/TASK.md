---
schema: fdtasks-spec/v3
id: FDEC-340
title: "Manage task-owned scratch for local verification"
type: Correction
area: governance
component: local-verification
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-20T15:18:13Z
created_by: codex
atomicity:
  outcomes: ["Local verification commands can use a single automatically cleaned lifetime for their newly created scratch."]
  packets: ["Add the managed runner and its focused boundary checks and usage instructions."]
  independent_acceptance: false
  boundary_reason: "The runner and its direct checks implement one owned scratch lifetime."
---

# FDEC-340 - Manage task-owned scratch for local verification

The repository owner authorized automatic cleanup for new verification
scratch after manually removing prior build intermediates. FDEC-050,
FDEC-051, FDEC-052 and FDEC-055 record repeated cleanup blockers.
FDEC-052's successful follow-up kept the Cargo target and temporary directory
within one managed lifetime. D006 still accepts caller-managed scratch and
the version publisher test has a specialized managed fixture.

Baseline 50b3f098688d3e1a49c619707c7bf0073dcc790d. Scope is scripts/Invoke-LocalVerification.ps1,
scripts/Test-LocalVerification.ps1, docs/verification/local-scratch.md and
this Correction's lifecycle records. Keep existing verification entry points
compatible. This changes local tooling only. Existing paths, permission changes,
production effects, interrupted tasks and previously denied deletions are outside
scope.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Route a successful and a failing child through the same scratch lifetime | Run powershell -NoProfile -File scripts/Test-LocalVerification.ps1. | Offline Windows PowerShell and Git. Each child receives distinct ignored scratch containing the Cargo target and Windows temporary directories. Nested outputs and Windows read-only Git files are removed. Child outputs and exit codes are preserved after successful cleanup. Parent environment and adjacent fixtures persist. |
| AC-02 | Enforce ownership and path boundaries | Run the same focused script against isolated redirect and ignore fixtures. | Offline Windows PowerShell and Git. An unignored or redirected scratch parent prevents launch. A reparse entry is never traversed, the adjacent fixture remains intact, and unexpected redirection or cleanup failure is visible. |

Document usage for trusted synchronous verification commands and limits on
denied cleanup, lingering processes and host interruption. Record exact
verification and an independent objective review before closure.
