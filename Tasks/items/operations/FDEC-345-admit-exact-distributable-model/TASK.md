---
schema: fdtasks-spec/v3
id: FDEC-345
title: "Admit a separately distributable model"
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
  outcomes: ["Establish separate exact-artifact admission and redistribution rights for a compatible public model package."]
  packets: ["Establish separate exact-artifact admission and redistribution rights for a compatible public model package."]
  independent_acceptance: false
  boundary_reason: "Single verifiable operational outcome with direct authority, compatibility and failure boundaries."
---

# FDEC-345 - Admit a separately distributable model

Establish separate exact-artifact admission and redistribution rights for a compatible public model package.

Use only already lawful, operator-selected inputs in an approved local environment and the existing model, license and compatibility controls. There is no authority to train, repack, obtain a private dataset, or disclose weights. Freeze exact bytes, license obligations, public and commercial-use terms, model format, package size and digest, provenance and compatibility. Apply the FDUpdate documented size ceiling and preserve the decision barring the known oversized stock package. Leave this item open if any required decision or eligible artifact is missing.

Inputs are the exact accepted D007 evidence, D008 closure and FDEC-057 accepted source, task dependency receipts and the artifact-specific authority applicable to this operation. Bind current task, source, paths, command, environment and evidence at readiness under FDTasks 5.13. Repository changes are limited to directly applicable existing release controls or documentation explicitly named below and this task's records. Maintain artifact-specific rights and compatibility, keep secrets and private materials out of Git, and use only approved production paths. On mismatched or uncertain effects, stop, preserve the prior accepted state and reconcile the exact effect before considering a retry.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | An exact eligible model has distinct rights and admission records. | Inspect authorized evidence, measure the exact permitted local package, check model/format compatibility and assess the admitted notices and terms against the FDUpdate destination. | Both references independently bind the same eligible artifact, with exact size and digest; no external publication occurs. |
| AC-02 | Missing authority, mismatched inputs or failed verification stops the affected action. | Exercise the corresponding negative case with local bounded inputs or inspect prior evidence for an equivalent exact negative. | Unknown rights, oversized package, incompatible bytes or missing authorization prevents admission. |

Record source and policy identities, exact evidence paths and hashes, outcomes, limitations and cleanup. Production operations require separate side-effect authorization. A local fixture, a hosted build, and the D008 review do not by themselves establish issuance.
