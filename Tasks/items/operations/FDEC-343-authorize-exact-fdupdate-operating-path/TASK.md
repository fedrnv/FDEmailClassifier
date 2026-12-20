---
schema: fdtasks-spec/v3
id: FDEC-343
title: "Qualify the exact FDUpdate operating path"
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
  outcomes: ["Establish a verified and separately authorized FDUpdate configuration for the accepted publication route."]
  packets: ["Establish a verified and separately authorized FDUpdate configuration for the accepted publication route."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-343 - Qualify the exact FDUpdate operating path

Establish a verified and separately authorized FDUpdate configuration for the accepted publication route.

Use the existing docs/release/fdupdate activation contract and only the approved FDUpdate administrator channel and repository configuration. Obtain administrator confirmation of the public exact-bound repository, server/API compatibility and origin/project/key, exact GitHub repository, workflow ref, ref and reviewer-protected environment, target tuples and supported provenance mode. Qualify the isolated single-use runner, pinned publisher/verifier, protected read-only inputs and cleanup. Obtain independent activation review on the exact candidate before enabling the installed manual route; any required installation needs separate explicit authority, reviewed exact workflow bytes and release approval as required by the existing activation contract. Scope includes only applicable FDUpdate release controls and this task's evidence. This item does not dispatch a release.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Exact administrator settings, protected environment and runner/activation boundary are confirmed. | Run reviewed local staging and runner qualification steps in docs/release/fdupdate/README.md and match the redacted administrator and activation readbacks against the exact template and target tuples. | Exact configuration, qualified runner evidence and independent activation review are bound; any separately authorized activation is proven by exact readback. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Missing exact binding, approval, runner isolation or supported provenance mode keeps the route unavailable. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
