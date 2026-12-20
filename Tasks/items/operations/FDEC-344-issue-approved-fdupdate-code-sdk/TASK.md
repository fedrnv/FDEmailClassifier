---
schema: fdtasks-spec/v3
id: FDEC-344
title: "Issue approved FDUpdate code and SDK packages"
type: Task
area: operations
component: operational-public-distribution
epic_id: FDEC-EPIC-D016
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-343]
created_at: 2026-12-20T19:37:09Z
created_by: codex
atomicity:
  outcomes: ["Publish and verify the explicitly authorized public FDUpdate code and SDK packages."]
  packets: ["Publish and verify the explicitly authorized public FDUpdate code and SDK packages."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-344 - Issue approved FDUpdate code and SDK packages

Publish and verify the explicitly authorized public FDUpdate code and SDK packages.

For the approved version and inventory, use the existing scripts/fdupdate, docs/release/fdupdate and reviewed manual workflow path. Include the required SDK/libraries, CLI and server packages for the authorized targets. Each separately authorized package dispatch uses the exact inspected license audit, notices, public free-use wording, reproducible assembly digest, trusted verifier and signed manifest, dry-run/staging and local artifact checks, correct runner and exact approved destination. Record per-package upload, registration, public download and readback. Exclude uncleared weights or data.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Real authorized code/SDK registration and public download match the exact approved assets. | Verify signed assets and local staging before each approved manual dispatch, then reconcile public stream metadata and download size, digest and notices to the signed evidence. | Every required package has an exact authorized FDUpdate receipt or a documented open blocker. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Missing approval, byte or target mismatch or unsupported retry leaves the package unissued or requires reconciliation, with earlier accepted state preserved. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
