---
schema: fdtasks-spec/v3
id: FDEC-333
title: "Run the local topic-only Inbox integration gate"
type: Task
area: quality
component: topics-only-inbox-gate
epic_id: FDEC-EPIC-D014
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-331, FDEC-332]
created_at: 2026-12-17T19:54:02Z
created_by: "owner-requested mail integration Goal"
atomicity:
  outcomes: ["Verify one frozen topic-only execution candidate across artifact admission, native inference and the FDFiles SDK boundary."]
  packets: ["Deliver this outcome and verify its directly affected boundaries locally."]
  independent_acceptance: false
  boundary_reason: "The result and its failure and identity contracts are verified together."
---

# FDEC-333 Run the local topic-only Inbox integration gate

Run one focused local gate with the frozen source, SDK and exact reduced
artifact under current scoped admission. Use invented email. Record quality
observations as diagnostic output rather than a new measured quality claim.
Verify request/revision invalidation, disabled or revoked authority, and
absence of specialist payloads. Real weights may be accessed only within the
applicable owner decision, license and exact current-use scope.

| ID | Scenario and expected result |
| --- | --- |
| AC-01 | The pinned candidate starts and classifies an invented Inbox message through the bound SDK and emits valid topic-only v1 output. |
| AC-02 | A revision or authority change fences the result. Unavailable admission/model leaves normal Inbox processing usable and unclassified. |

Refresh authoritative main and use exact source, policy, environment and
acceptance evidence for the published claim when dependency-ready. Keep
model payloads, private keys, live mail, deployment and hosted acceptance
outside this task. Planning source `751eff23472724bf6aad22156c215642a4286628`.
