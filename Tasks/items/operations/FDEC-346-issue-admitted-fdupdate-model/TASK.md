---
schema: fdtasks-spec/v3
id: FDEC-346
title: "Issue the admitted FDUpdate model separately"
type: Task
area: operations
component: operational-public-distribution
epic_id: FDEC-EPIC-D016
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-343, FDEC-345]
created_at: 2026-12-20T19:37:09Z
created_by: codex
atomicity:
  outcomes: ["Publish and verify the exact separately admitted and authorized FDUpdate model package."]
  packets: ["Publish and verify the exact separately admitted and authorized FDUpdate model package."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-346 - Issue the admitted FDUpdate model separately

Publish and verify the exact separately admitted and authorized FDUpdate model package.

Use only the existing reviewed FDUpdate manual route and a separately approved model manifest and dispatch. Match independent admission and rights decisions, signed artifact and compatibility/size evidence, documented public-use terms, approved model digest and exact protected destination and target. Verify local staging before dispatch, then reconcile public registration, metadata and download evidence. This model dispatch is distinct from code/SDK publication.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | The exact admitted model has a real public FDUpdate receipt. | Verify approved model signed identity and local staging, and match the authorized manual-run receipt and independently downloaded package against the admitted metadata and bytes. | Published digest, target, format, license notices and permitted public wording match the separate decisions. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | A different digest, missing decision or unapproved rights cannot lead to issuance; uncertain effects are reconciled. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
