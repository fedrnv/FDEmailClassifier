---
schema: fdtasks-spec/v3
id: FDEC-332
title: "Return request-bound topics through the Python SDK"
type: Task
area: ai
component: topics-only-bound-cpu
epic_id: FDEC-EPIC-D014
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-331]
created_at: 2026-12-17T19:54:02Z
created_by: "owner-requested mail integration Goal"
atomicity:
  outcomes: ["Open the admitted topic-only candidate in a guarded CPU runtime and deliver a request-bound classification-v1 envelope."]
  packets: ["Deliver this outcome and verify its directly affected boundaries locally."]
  independent_acceptance: false
  boundary_reason: "The result and its failure and identity contracts are verified together."
---

# FDEC-332 Return request-bound topics through the Python SDK

Expose an explicit topic-only preparation entry point for the Python SDK
and keep the existing host-controlled start, cancellation and result binding
protocol usable by FDFiles. Use the evaluated 833 topics prompt and existing
controlled CPU inference. Bind exactly the candidate, current authority,
subject and body. Preserve multi-topic and abstention, with unknown priority
and security and review action in the version-1 envelope. The full selected
runtime and C ABI must retain their existing contract.

| ID | Scenario and expected result |
| --- | --- |
| AC-01 | A signed synthetic native CPU fixture returns well-formed bound topics and abstention through the real Python SDK, with no excluded role path. |
| AC-02 | Wrong request, candidate substitution, authority change, cancellation and timeout are rejected or return the documented safe outcome before result publication. |
| AC-03 | Existing full-selected native and Python compatibility checks pass. |

Refresh authoritative main and use exact source, policy, environment and
acceptance evidence for the published claim when dependency-ready. Keep
model payloads, private keys, live mail, deployment and hosted acceptance
outside this task. Planning source `751eff23472724bf6aad22156c215642a4286628`.
