---
schema: fdtasks-spec/v3
id: FDEC-258
title: "Reconcile exact dependency license exceptions"
type: Correction
area: governance
component: dependency-license-policy
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-04T10:43:23.650Z
created_by: codex
atomicity:
  outcomes: ["Reconcile the dependency license check with documented exact-version terms and notices for the four BSD-3-Clause packages blocking FDEC-025."]
  packets: ["Audit the exact packages and implement narrowly scoped license-check exceptions with focused positive and negative verification."]
  independent_acceptance: false
  boundary_reason: "The exact-version exceptions and their documented license evidence jointly define one fail-closed license-check boundary."
---

# FDEC-258 - Reconcile exact dependency license exceptions

## Goal and source baseline

At `337a5c823ddcd9539d1173e260c0b6cfb11f87ad`, the local license checker rejects the BSD-3-Clause terms required by already locked `encoding_rs 0.8.44` and `subtle 2.6.1`; a preserved FDEC-025 candidate additionally needs `ed25519-dalek 2.2.0` and `curve25519-dalek 4.1.3`. The project has no documented exact-package exception or notice audit for these packages. Resolve this bounded development-process defect without creating a global BSD permission. Inspect actual upstream package terms first; stop and document any conflicting or unavailable terms.

## Scope and compatibility

Only `deny.toml`, a new exact-version audit and copied unmodified applicable license/notice texts under `docs/api/`, focused tests directly checking this policy, and this task's append-only records. Preserve all accepted historical audit records and existing allowlist. Package-specific exceptions must match exact name and version; new package versions and other BSD packages remain unapproved. Document source, locked version, upstream license text and hash, compatibility, attribution obligations, modifications and intended distribution for each exact package. A passing checker is not a full supply-chain audit, model approval, permission to distribute, or release authorization. FDEC-047 remains open; other graph additions must receive their own documented review.

## Acceptance matrix

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | Four exact BSD package terms and notices. | Inspect pinned upstream package manifests and bundled notices; validate audit hashes. | Local cached exact crates and preserved candidate locks | Terms and conditions are documented with exact identities; missing or conflicting inputs stop the change. |
| AC-02 | Current and preserved candidate dependency graphs. | Run offline cargo-deny licenses for root and Python graphs using candidate inputs. | Local checkout and isolated candidate workspace | Exact audited packages satisfy the check while all other existing license rules remain enforced. |
| AC-03 | Unapproved package and version. | Focused synthetic negative checker tests. | Local synthetic Cargo graphs | Unlisted BSD package and changed version are rejected; original configuration and sources remain unchanged by tests. |

## Preemption and continuation

Interrupt the published owner `codex` task FDEC-025 in FDEC-EPIC-D004, currently Blocked at `337a5c823ddcd9539d1173e260c0b6cfb11f87ad`. Its checkpoint is `Tasks/items/foundation/FDEC-025-model-registry-and-hot-reload/evidence/use-verifier-license-checkpoint-v1.md`, SHA-256 `af97ae831892308fca95665a6c34400d2bae12f484a2fd1b65b03dad62d3b79a`, recording exact stash, backup patch, tests, resources, limitations and next action. This correction addresses its demonstrated blocking license check. After this correction closes or reaches a bounded stop, immediately revalidate and resume that exact task in a fresh turn, before another preemption. No real model, emails, credentials, CUDA, or distribution is authorized here.
