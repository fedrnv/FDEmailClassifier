---
schema: fdtasks-spec/v3
id: FDEC-264
title: "Probe selected provider weights on synthetic text on CPU"
type: Task
area: ai
component: selected-provider-portability
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-016]
created_at: 2026-12-05T09:05:00.000Z
created_by: codex
atomicity:
  outcomes: ["Verify the two identified selected provider weights can process a bounded synthetic input locally on CPU under a documented narrow use assessment."]
  packets: ["Assess the exact private diagnostic scope, verify artifact and executable identities, and record bounded sequential CPU probe results."]
  independent_acceptance: false
  boundary_reason: "The diagnostic result is meaningful only with the assessed scope, exact artifact identities and bounded execution together."
---

# FDEC-264 - Probe selected provider weights on synthetic text on CPU

## Goal and scope

Assess the existing rights evidence for a private diagnostic of the two exact
selected provider GGUFs, and if supported, run each sequentially on CPU using
only an invented non-sensitive input. Verify the pinned provider and executable
hashes before execution; use bounded context, threads, output, memory and time.
Keep weights and generated output in protected local storage. Publish no private
text, weight, adapter, credential or generated model output.

This diagnostic does not load the complete classifier, use historical dataset
records or real mail, authorize distribution or FDFiles activation, measure
classification quality, or satisfy the accepted FDEC-087 return contract. If a
material applicable rights restriction is found, stop the probe and record it.
Allowed implementation paths: this task's append-only events and evidence.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private diagnostic use | Review existing source and use evidence and independently review the exact scope. | Record a traceable decision and unresolved wider-use boundaries before execution. |
| AC-02 | Exact providers and executable | Verify protected artifact and executable SHA-256 identities before any model load. | Only both selected providers and the pinned CPU executable are used; mismatches stop execution. |
| AC-03 | Bounded synthetic CPU diagnostic | Sequentially execute each provider on the same invented text with bounded CPU resources, capturing private output and public metadata only. | Record exit status and resource bounds honestly; no real mail or historical records are used. |

