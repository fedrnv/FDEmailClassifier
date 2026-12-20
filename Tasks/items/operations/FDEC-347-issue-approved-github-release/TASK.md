---
schema: fdtasks-spec/v3
id: FDEC-347
title: "Issue the approved GitHub Release"
type: Task
area: operations
component: operational-public-distribution
epic_id: FDEC-EPIC-D016
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-20T19:37:09Z
created_by: codex
atomicity:
  outcomes: ["Publish and verify the independently approved GitHub Release and exact authorized distribution archives."]
  packets: ["Publish and verify the independently approved GitHub Release and exact authorized distribution archives."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-347 - Issue the approved GitHub Release

Publish and verify the independently approved GitHub Release and exact authorized distribution archives.

Use existing scripts/publish, release documentation and applicable reviewed manual workflow. Verify source, version/tag, supported targets, authorized artifact set, build provenance, separate release and credential review, signed assets and checksums, license, privacy, notices, local dry-run and install/API checks before issuance. Do not include an uncleared model or dataset; any model bytes or model reference that the release carries must be covered by separate applicable approval and rights evidence. Record exact manual run, release URL and published assets, with clear free/commercial terms for cleared code.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | The approved GitHub Release and assets are genuinely accessible and byte-identical to the authorized package set. | Check exact local dry-run, signed manifest, archive names and checksums before approved dispatch, then download and inspect the released assets and release metadata. | Real release URL, tag/source identity, asset receipts and local package verification match the binding decisions. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Missing signed identity, notices, credentials review or operator decision blocks issue; incorrect or uncertain publication is reconciled. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
