---
schema: fdtasks-spec/v3
id: FDEC-348
title: "Issue the applicable approved registry packages"
type: Task
area: operations
component: operational-public-distribution
epic_id: FDEC-EPIC-D016
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-347]
created_at: 2026-12-20T19:37:09Z
created_by: codex
atomicity:
  outcomes: ["Publish and verify approved registry packages corresponding to the exact public distribution release."]
  packets: ["Publish and verify approved registry packages corresponding to the exact public distribution release."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-348 - Issue the applicable approved registry packages

Publish and verify approved registry packages corresponding to the exact public distribution release.

Use existing release and registry paths for crates.io, PyPI and containers as required by the accepted distribution and approved target inventory. Record explicit reviewed applicability decisions for any excluded destination; a silent skip leaves the obligation open. Require separate destination-specific approvals, scoped credential review, exact build and artifact identities, license/notices and local install/integrity checks. Do not bundle uncleared weights or datasets. Preserve previous registry coordinates and recovery policy.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Approved registry package coordinates resolve to the authorized distribution artifacts. | Verify direct packaging and signed identities locally before each separately authorized issue, then reconcile registry coordinates and retrieve and inspect the immutable published identities. | Each applicable destination has real exact publication receipts and matching package provenance and notices. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Missing scope or approval, invalid package or mismatched immutable package coordinates stays blocked. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
