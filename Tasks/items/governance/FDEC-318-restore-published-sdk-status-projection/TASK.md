---
schema: fdtasks-spec/v3
id: FDEC-318
title: "Restore projection of accepted SDK status events"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-13T18:56:11Z
created_by: codex
atomicity:
  outcomes: ["Restore the native 5.6 repository projection for the published manual SDK status stream."]
  packets: ["Recognize the exact accepted transitions in the existing reader and verify the accepted and rejected cases."]
  independent_acceptance: false
  boundary_reason: "The accepted event identities and their read-only interpretation form one compatibility boundary."
---

# FDEC-318 - Restore projection of accepted SDK status events

At published base b1e34b1b294878b042b36914c252e9da070d27f4 the native 5.6 repository validator raises
Ambiguous status transition because five accepted FDEC-029, FDEC-030 and
FDEC-031 status events use the manual spelling In Progress. FDEC-252 covers
only earlier FDEC-022 events. Restore the projection through the existing
read-only compatibility path. If an additional exact record prevents the same
positive projection, confirm that it belongs to the same compatibility defect
before including it.

Scope covers the developer-adoption compatibility reader under
scripts/validate_tasks, a directly affected local compatibility test, and this
item's append-only events, evidence and first closure request. Require the exact
published path and content identity. Preserve accepted history, runtime pins,
owner exceptions and status semantics for all other inputs. Native 5.13
qualification, dispatch authorization, broader parser recovery, product changes
and hosted workflows are outside scope. A different blocker needs its own
reported trigger. Keep the existing FDEC-087 checkpoint and its restart condition.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Production repository projection reads accepted SDK events | Run powershell -NoProfile -File scripts/validate_tasks/repository.ps1 and inspect the three statuses via -AsObject | Current Windows checkout and accepted ledger. FDEC-029, FDEC-030 and FDEC-031 all project Blocked, with accepted event bytes preserved. |
| AC-02 | Compatibility remains limited to published identities | Run the focused local compatibility check of missing or changed known identity and unpublished equivalent spelling, including ordinary legacy projection | Windows PowerShell with a disposable fixture or local injected negative inputs. Known changed or absent identity and unknown spelling reject, and FDEC-022 retains its accepted projection. |

Record the source and policy identities, exact local checks, review of the scoped
diff, results and cleanup. Restore only projected state. Each SDK item's own
published prerequisites and acceptance still govern its formal closure.
