---
schema: fdtasks-spec/v3
id: FDEC-270
title: "Stage only the selected protected native model snapshots"
type: Task
area: ai
component: selected-model-snapshot-optimization
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-269]
created_at: 2026-12-05T16:40:00Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Prepare protected native model snapshots only for a host-selected profile while retaining the existing integrity and ownership guarantees."]
  packets: ["Bind selective protected staging to native startup and Python preparation with matching lifetime, budget, identity and negative tests."]
  independent_acceptance: false
  boundary_reason: "Selective staging and startup checks must be verified together so missing or substituted model snapshots cannot be executed."
---

# FDEC-270 - Profile-aware protected native snapshots

## Goal and scope

The owner prioritizes non-pruning model optimization before FDFiles integration.
Candidate preparation currently authenticates and retains the complete signed
classifier snapshot; native preparation then creates another protected copy of
all three model files even when the host will run only one or two. Make native
preparation accept the already defined nonempty role profile and create protected
copies only for its selected roles on Linux and Windows. Keep verification and
the retained original snapshot of the complete candidate unchanged; this task
does not claim to eliminate those originals or measure full-service RSS.

The existing no-profile preparation continues to stage all three. Expose the
same `model_roles` option through Python `prepare_native`; omit or `None` means
full. A prepared bundle may start a nonempty subset of its staged roles, including
the existing full-preparation/partial-start case, but requesting any role without
its protected snapshot must fail before native loading. Preserve exact identity,
signed observation and request-profile binding, quota accounting, exclusive
preparation ownership, drop order, cross-process protections, cancellation and
partial-failure rollback. Do not silently substitute files or widen native model
hash guards. No real mail, trained weights, CUDA, deployment or redistribution.

Allowed implementation paths: `crates/core/src/models/selected.rs`,
`crates/core/src/models/selected/`, `crates/core/src/runtime/selected.rs`,
`crates/core/src/runtime/selected/`, `bindings/python/src/`,
`bindings/python/python/fdemailclassifier/`, `bindings/python/tests/`,
`bindings/python/README.md`, and this task's append-only records and first
closure version request. Use only public synthetic signatures and fixtures.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Every profile and full default on Windows and Linux | Focused snapshot-budget and identity tests with synthetic model bytes | Only selected native copies are reserved and staged; every staged identity is verified and all originals remain retained. |
| AC-02 | Missing roles, startup and request binding | Direct Rust and Python tests of matching and nonmatching preparation/start profiles, plus random-weight CPU startup | Missing roles fail before native loading; allowed subsets start and output remains bound to the exact running profile. |
| AC-03 | Failure, resource lifetime and compatibility | Focused negative, rollback, protected-handle and existing full-path tests | Partial failures and shutdown release all reservations and handles in order; old callers retain full-profile behavior. |
