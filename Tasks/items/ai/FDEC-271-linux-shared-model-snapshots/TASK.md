---
schema: fdtasks-spec/v3
id: FDEC-271
title: "Share verified Linux model snapshots with the native engine"
type: Task
area: ai
component: linux-selected-model-snapshot-optimization
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-270]
created_at: 2026-12-05T17:07:32.411Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Allow a selected Linux classifier candidate and its native engine to share one immutable verified copy of each model."]
  packets: ["Stream model inputs into sealed snapshots, expose immutable bytes and reuse their leases through the selected and Python APIs with identity, quota, ownership and compatibility checks."]
  independent_acceptance: false
  boundary_reason: "The shared byte view and native lease must have the same proven immutable identity and lifetime before either is usable."
---

# FDEC-271 - Shared immutable Linux model snapshots

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning. Linux currently reads each verified GGUF into a heap allocation and
then creates a second sealed memfd for the native engine. Provide an explicit
opt-in selected-registry and Python candidate mode that streams each of the
three GGUF inputs into a private sealable memfd, verifies exact length and
SHA-256, seals against mutation and shrinking, and safely exposes an immutable
byte view while sharing the same retained lease with native preparation. The
full candidate, signed identities, small non-GGUF artifacts, running role
selection and request bindings remain verified. Existing API defaults and
Windows behavior remain unchanged; an explicit unsupported request fails
closed rather than silently downgrading.

Preserve stable public snapshot bytes, pinned descriptor and seal checks,
quota reservations, lifetime and drop order, shutdown, cross-process behavior,
parallel ownership and rollback on all failure paths. Source mutation must not
change a returned snapshot. No new model identity is admitted and no model,
real email or credentials are transferred or logged. Do not remove existing
runtime identity guards, use pruning, deploy, publish weights or integrate
FDFiles. Synthetic data and a random-weight technical GGUF are sufficient.

Allowed implementation paths: `crates/core/src/models/`,
`crates/core/src/models/selected.rs`, `crates/core/src/runtime/selected/`,
`bindings/python/src/`, `bindings/python/python/fdemailclassifier/`,
`bindings/python/tests/`, `bindings/python/README.md`, and this task's
append-only records and first closure request. The Linux VPS is authorized for
private, bounded CPU-only test work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Three model snapshots and selected native roles in opt-in Linux mode | Synthetic Rust and Python tests of all seven profiles, byte views, exact hashes and quota before and after preparation | One budgeted sealed model copy per input is reused without a second native copy; small metadata and every requested role remain correct. |
| AC-02 | Integrity, protected handles, lifetimes and failures | Direct Linux tests of source modification, malformed/truncated/oversized input, digest mismatch, descriptor seals, budget rejection, rollback, dropped candidate with retained lease and unsupported mode | No mutable or substituted bytes are used; all resources are released at the correct lifetime boundary and failures are atomic. |
| AC-03 | Existing default and CPU runtime compatibility | Existing Windows default tests; Linux default and opt-in Python checks and native CPU startup with random technical GGUF | Defaults retain existing behavior, Windows rejects Linux-only opt-in, and protected shared snapshots support real CPU startup without admitting new identities. |
