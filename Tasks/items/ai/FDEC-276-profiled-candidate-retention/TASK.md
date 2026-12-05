---
schema: fdtasks-spec/v3
id: FDEC-276
title: "Retain only selected candidate model files"
type: Task
area: ai
component: profiled-candidate-retention
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-271, FDEC-275]
created_at: 2026-12-05T19:54:27.200Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Reduce candidate snapshot memory to the selected model roles while preserving bundle verification and use boundaries."]
  packets: ["Bind a profile at candidate preparation, stream-verify unretained model files, retain only selected immutable snapshots, and expose and test the same contract through Python."]
  independent_acceptance: false
  boundary_reason: "Partial retention, complete identity verification and profile-bound native use must be delivered together to avoid unsafe or unusable candidates."
---

# FDEC-276 - Profiled candidate retention

## Goal and scope

The owner prioritizes non-pruning model optimization before integration. FDEC-272
showed that native startup loads only requested roles but candidate preparation
still retains all three model files, causing a one-role F16 case to charge about
3.9 GiB at startup. Add an explicit nonempty role profile at language-bound
candidate preparation, expose it as an optional `model_roles` keyword in the
Python `prepare_candidate` API, and preserve existing full-profile defaults.

Validate the complete signed manifest, selection and small component metadata as
before. Verify every unselected model's digest, length, file type and configured
per-file limit using bounded streaming without retaining its bytes, while selected
models keep the existing immutable, quota-accounted snapshots. Keep the
unretained components' checked identities explicitly distinct from retained
bytes; never allow them to be opened or used by expanding a later profile.
Native preparation may use only a subset of the retained profile and must fail
closed on expansion; result and authority bindings remain exact for the actual
runtime profile. Retain all six small metadata components and their existing
validation. Preserve process, fork, quota, cancellation, ownership and
lifetime guarantees; all temporary reservations must unwind on failure.
The original public full-candidate and activation API must remain compatible.

Use synthetic fixtures and the authorized Linux VPS for local tests. No trained
weights, actual mail, model admission, guard widening, pruning, redistribution,
CUDA, deployment, release or FDFiles integration are in scope. This change is
not a real-mail grant or model-accuracy claim.

Allowed paths: `crates/core/src/models/`, `crates/core/src/runtime/selected/`,
`bindings/python/src/candidate.rs`, `bindings/python/python/fdemailclassifier/`,
`bindings/python/tests/`, `bindings/python/README.md`, and this task's
scripts/evidence/events and first closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Seven candidate profiles and original default | Focused synthetic Rust and Python tests, with shared Linux and normal snapshots where supported | Only chosen model bytes are retained; all six metadata files and signed identities remain verified; default API still retains all. |
| AC-02 | Integrity, mismatched profiles and failures | Negative tests for omitted-file corruption, size, type and streaming errors; profile expansion, tampered signatures, budget rollback and lifecycle | Every required verification fails closed; no unretained model can be used or counted as retained; failed work releases its resources. |
| AC-03 | Native use and memory accounting | Test selected native preparation, exact result profile binding, lifetimes and random-weight technical startup on Linux; compare retained bytes by profile | Only requested retained roles can run; profile identity, ownership and quota remain correct; report actual synthetic resource accounting without accuracy claims. |
