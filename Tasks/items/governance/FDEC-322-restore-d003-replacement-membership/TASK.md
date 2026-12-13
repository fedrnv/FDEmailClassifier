---
schema: fdtasks-spec/v3
id: FDEC-322
title: "Restore the accepted D003 replacement membership"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-13T22:22:19Z
created_by: codex
atomicity:
  outcomes: ["Restore the accepted D003 replacement in effective Epic membership."]
  packets: ["Bind the accepted cancellation and existing replacement to one explicit D003 recovery and verify both repository projections."]
  independent_acceptance: false
  boundary_reason: "Historical identity and effective membership must be verified together."
---

# FDEC-322 - Restore the accepted D003 replacement membership

At published base 9af803382c4f813106b3326af63a481f230bc56d, D003 retains FDEC-259 and FDEC-260 as
members even though the published FDEC-259 cancellation names FDEC-260 as its
already published, outcome-preserving replacement. FDEC-259 is Cancelled and
FDEC-260 is Done. A normal membership replacement rejects the already present
destination, and Epic closure correctly requires every effective member Done.

Append a single D003 recovery record for this exact historical relationship.
Bind the definitions, cancellation, and both membership additions to their
accepted Git and checkout identities. Check exact cardinality and reject
unverifiable or ambiguous recovery declarations. Preserve the cancelled task,
its recorded status and immutable history, and the replacement's existing
membership and status. Apply the same effective membership to current and
time-bounded Epic projection. This is a fixed compatibility recovery under
the existing developer policy, without a general cancellation rule.

Scope is scripts/validate_tasks repository and Epic membership projection,
its focused fixture, the recovery event and this Correction's append-only
lifecycle records. D003 gate dependencies, gate and review records, Epic
closure proofs and pins, task definitions, native qualification, product,
release and actual-model acceptance remain outside this correction.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Project exact published replacement | powershell -NoProfile -File scripts/validate_tasks/test-d003-membership-projection.ps1 | Windows PowerShell, published ancestry and disposable Git fixture. Current and post-recovery snapshots retain one Done FDEC-260 and preserve Cancelled FDEC-259 as historical; earlier snapshots retain both original memberships. |
| AC-02 | Reject invalid or ambiguous declarations and preserve ordinary cancellation semantics | powershell -NoProfile -File scripts/validate_tasks/test-d003-membership-projection.ps1 and powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | Windows PowerShell and disposable Git fixture. Wrong, unpublished, stale or duplicate recovery identity rejects, and recovery does not apply to other cancellations. |

Record tested source, rule identities, exact local outcomes, diff review and
cleanup before closing this Correction. The D003 gate remains Done and
review R001 Accepted at the published synthetic development candidate ce0940e.
