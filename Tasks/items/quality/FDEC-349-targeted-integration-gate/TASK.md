---
schema: fdtasks-spec/v3
id: FDEC-349
title: "Targeted integration gate"
type: Task
area: quality
component: operational-public-distribution
epic_id: FDEC-EPIC-D016
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-343, FDEC-344, FDEC-345, FDEC-346, FDEC-347, FDEC-348]
created_at: 2026-12-20T19:37:09Z
created_by: codex
atomicity:
  outcomes: ["Verify the integrated operational distribution on exact real published receipts through a targeted local gate."]
  packets: ["Verify the integrated operational distribution on exact real published receipts through a targeted local gate."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-349 - Targeted integration gate

Verify the integrated operational distribution on exact real published receipts through a targeted local gate.

Use only local acceptance and docs/verification or this task's evidence. Verify authorized exact receipts, code and model separation, installation, update and rollback/recovery on approved non-production fixtures, public archive/registry identities, notices, privacy and cross-destination consistency. Freeze the exact candidate, receipts and accepted outcomes before independent review. Receipt tests cannot replace separately required pre-issuance checks.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | The real authorized release is installable and each destination and recovery boundary passes. | Run targeted local signed-asset, receipt, install/update/rollback and direct changed-area boundary checks on the frozen candidate and published artifacts. | Every applicable authorized destination has exact real evidence; missing receipts or failed local checks keep the gate open. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Invalid/missing receipt, altered artifacts or failed rollback blocks the result without issuing additional live effects. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
