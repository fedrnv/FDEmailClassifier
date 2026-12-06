---
schema: fdtasks-spec/v3
id: FDEC-312
title: "Expose the optimized quantized worker to a trusted local Rust host"
type: Task
area: ai
component: quantized-host-interface
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-308, FDEC-309, FDEC-310, FDEC-311]
created_at: 2026-12-06T23:58:31.096Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Provide a usable host-controlled Rust interface to the optimized quantized shared classifier."]
  packets: ["Expose opaque preparation, worker, bound request and same-worker recheck through one fail-closed host contract."]
  independent_acceptance: false
  boundary_reason: "A usable optimized host contract requires preparation, execution and bound result checking together."
---

# FDEC-312 - Trusted local quantized Rust host interface

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. The shared Q8/Q4/Q5 candidate, worker, one-use bound request
and no-second-snapshot recheck are currently inaccessible outside the core
crate. Expose one feature-gated Linux 64-bit Rust host interface that makes the
existing optimized path usable by a trusted local caller. Provide opaque
preparation from an existing selected manifest, shared-snapshot registry, exact
lineage and both signed uses; a bounded owned pair for a fresh host callback;
fixed or adaptive CPU worker start with an owned host resource guard; all seven
nonempty role subsets; request submission, cancellation and distinct typed
native-context failure; one-use receipt/input binding; classification access;
and same-worker fresh paired recheck without a second snapshot. Preserve the
ordinary F16 interface and deny its legacy binding to the quantized worker.

The host must independently supply and protect issuer trust, clock, current
status and rollback floor, input permission, consent, lease and atomic
publication. This public local software interface is not model admission, a
rights decision, a publication fence, distribution permission or deployment.
Signatures from a caller-selected key alone cannot establish trust. The source
callback must not block indefinitely and no callback may leak model or message
data. Preserve process isolation, memory/snapshot budget, queue, cancellation,
timeout, worker teardown and default tuple guards. Do not expose protected
paths, weights, keys, native handles, identity fields or forgeable result
constructors. Reject oversized owned documents before allocation. Do not add a
GPU path, raw-mail logging, real or historical mail, trained weights, rights
decision, threshold change, model redistribution, FDFiles integration or
release. Python bindings remain in the separately owner-authorized FDEC-032
scope; this task supplies their direct Rust contract.

Verify a separate consumer can compile against only the public surface and
cannot construct protected types; run real technical Q8 and Q5 CPU workers via
the public host contract for all relevant role subsets, fixed/adaptive paths,
unique receipt and exact input, same-worker recheck and no duplicate snapshot,
revocation, untrusted or oversized input, wrong worker, queue/cancel/timeout,
fork and teardown. Use only synthetic signed data and public random technical
fixtures; verify existing F16/default denial and an ordinary non-synthetic
build. Obtain independent engineering review. Test-only guards do not grant
production use or demonstrate quality.

Allowed paths: `crates/core/src/models/selected`,
`crates/core/src/runtime/selected.rs`, `crates/core/src/runtime/selected`,
`crates/core/tests`, this task's scripts, evidence and events and its first
closure version request. Preserve accepted history and all private data.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Public host flow | External consumer compile and technical Q8/Q5 host workers across roles | An independently configured host can use the exact optimized worker and bounded result contract without access to protected internals. |
| AC-02 | Trust, ownership and failure | Synthetic paired-use, oversized, mismatch, cancellation, timeout, fork and quota tests | Invalid or stale observations and wrong identity fail closed; host and worker retain resources until teardown. |
| AC-03 | Compatibility and review | F16/default guard tests, normal build and independent review | Existing public APIs and default guards remain intact; no model rights, publication or release are implied. |
