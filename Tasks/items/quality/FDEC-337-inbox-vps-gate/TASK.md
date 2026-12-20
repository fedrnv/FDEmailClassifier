---
schema: fdtasks-spec/v3
id: FDEC-337
title: "Verify the integrated Inbox sorting candidate on the VPS"
type: Task
area: quality
component: inbox-vps-gate
epic_id: FDEC-EPIC-D015
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-336]
created_at: 2026-12-20T06:59:50Z
created_by: "owner-requested Inbox latency Goal"
atomicity:
  outcomes: ["Verify the published Inbox latency candidate across its learned artifact, host SDK and measured VPS request path."]
  packets: ["Deliver the bounded outcome and verify its direct boundaries."]
  independent_acceptance: false
  boundary_reason: "The focused gate checks the complete directly affected path on one exact candidate."
---

# FDEC-337 Verify the integrated Inbox sorting candidate on the VPS

Use one frozen candidate and exact FDEC-336 acceptance workload. Apply
the same intended host admission, input binding, sequential timing and
failure accounting in the isolated current VPS environment. Record any
unused authority or hardware assumptions and clean owned staging.

| ID | Scenario and expected result |
| --- | --- |
| AC-01 | The frozen integration candidate returns usable request-bound results through the host SDK and reproduces both FDEC-336 latency thresholds on the current VPS. |
| AC-02 | A rejected model or changed authority fences publication and leaves Inbox processing available without topics. |
