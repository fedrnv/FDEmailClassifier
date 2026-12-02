---
schema: fdtasks-spec/v3
id: FDEC-253
title: "Bound registry snapshot memory"
type: Bug
area: foundation
component: rust-inference-library
epic_id: FDEC-EPIC-D004
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-02T12:04:59.000Z
created_by: codex
atomicity:
  outcomes: ["Bound the aggregate immutable snapshot allocations of each local model registry across concurrent preparation, reload, rollback and retained views."]
  packets: ["Implement and verify per-registry snapshot accounting and recovery."]
  independent_acceptance: false
  boundary_reason: "Reservation, ownership lifetime and failure recovery jointly enforce one memory boundary."
---

# FDEC-253 — Bound registry snapshot memory

## Goal and source baseline

At published base `466cd9277cc2d51cb78efd60cef97636e227c97a`, FDEC-025
limits each model snapshot but `Registry::prepare` can retain an unbounded
number of individually valid snapshots. Repeated or concurrent reloads may
exhaust memory even when each model is within its configured limit. Add a
bounded aggregate budget for each registry, including candidates, active and
previous snapshots and retained views. Preserve atomic selection, rollback,
integrity checks and held-view lifetime. Do not claim a whole-process RSS cap:
other registries, native model contexts, allocator overhead and sealed native
copies have separate lifetimes and resource controls.

## Scope, safety and recovery

Only `crates/core/src/models` and directly necessary focused tests/docs; append
task and Epic records. Support an explicit total budget and a documented safe
default while preserving the existing constructor interface. Reserve capacity
before snapshot reads, fail safely when the budget is exhausted or input grows,
and release reservations only when the last owner drops the snapshot. No real
email, trained weight, admission authority, deployment or release is included.

## Acceptance matrix

| AC ID | Scenario | Local verification | Expected |
| --- | --- | --- | --- |
| AC-01 | Concurrent preparations and retained generations under a small explicit budget. | Focused synthetic Rust tests on supported local platforms. | Aggregate snapshot allocations stay bounded; overload is explicit; releasing last owners recovers capacity. |
| AC-02 | Invalid hash, changed or oversized input, failed activation and rollback. | Focused negative and existing registry tests. | Reservation is recovered and the prior model and revision remain intact. |
| AC-03 | Existing local cache-to-native compatibility. | Existing ignored technical random-weight GGUF test on authorized Linux CPU. | PASS without real model use or distribution. |

Record exact source/policy, commands, results, limitations and cleanup. Parent
D003 remains Active; the owner permits D004 software work only in parallel.
Task and Epic closure retain their existing prerequisites and independent review.
