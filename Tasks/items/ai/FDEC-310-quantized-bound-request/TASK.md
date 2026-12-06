---
schema: fdtasks-spec/v3
id: FDEC-310
title: "Bind a quantized worker result to its exact request"
type: Task
area: ai
component: quantized-bound-request
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-308, FDEC-309]
created_at: 2026-12-06T22:54:59.995Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Produce an opaque quantized classification bound to the exact worker and one request input."]
  packets: ["Carry worker-owned identity over a distinct response and consume a unique request receipt with its result and exact input."]
  independent_acceptance: false
  boundary_reason: "A bound result requires an inseparable worker response and request receipt contract."
---

# FDEC-310 - Quantized request and result binding

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and
excludes pruning and CUDA. Add a distinct crate-private quantized request,
one-use receipt and opaque bound-classification path to the existing shared
worker. The successful response must carry the opaque identity from the worker
that actually executed the request, after FDEC-309's final checks and, for an
adaptive retry, successful restoration. A legacy or synthetic worker without
that identity cannot issue a quantized bound result. Keep the legacy F16 result
binding unavailable for quantized shared workers and do not convert the new
identity to the old type.

Associate each accepted request and successful response by a unique unforgeable
request marker and a domain-separated digest of the exact accepted prepared
subject and body with length framing. Reject truncated and oversized input.
Receipt and result are non-cloneable and privately constructed; binding consumes
both, requires the matching marker and exact prepared input, and exposes only
the bound classification. Identical texts in different requests remain distinct.
Preserve bounded queue, cancellation and deadline semantics; failure, revoked
or mismatched authority, unsuccessful adaptive restore and native context limit
must not produce a bound classification. Provide an internal operation to
compare a bound result with a freshly rechecked retained quantized candidate and
both supplied signed uses; never directly compare unverified identities.

This contract does not establish trusted issuer, current rights, consent,
lease, cancellation after return, runtime configuration, or atomic publication.
The trusted host must enforce those separately at its publication boundary. No
public API, model admission, real or historical mail, trained weights, rights
decision, threshold change, distribution, FDFiles work or release. No pruning,
CUDA or hosted acceptance tests. Never log inputs, outputs, identities, paths,
model handles, grants or secrets. Use synthetic signed data and CPU fixtures.

Test a real technical worker and all seven role profiles; exact input and
cross-request receipt mismatches including identical text, one-time receipt,
legacy worker/receipt denial, different derivative and profile, both grant
revocations, current status failure, cancellation, deadline, queue saturation,
adaptive success/failure, teardown and compatibility. Use focused Linux CPU
tests, a normal non-synthetic shared build and independent engineering review.

Allowed paths: `crates/core/src/runtime/selected.rs`,
`crates/core/src/runtime/selected`, `crates/core/src/models/selected`, this
task's scripts, evidence and events and its first closure version request.
Preserve accepted history and all private weights, messages and credentials.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Worker-origin quantized result | Technical shared worker and legacy/synthetic negative tests | Only the successful actual quantized worker emits its opaque derivative identity; old result binding remains denied. |
| AC-02 | Request and current identity | Exact input, unique receipt, cross-request/candidate/profile and paired-use tests | Binding consumes matching receipt and result; current candidate comparison rechecks both signed uses and retained components. |
| AC-03 | Runtime lifecycle and compatibility | Cancel, deadline, queue, revoked status, adaptive and normal build tests plus independent review | Errors and failed restore cannot create a bound result; no public API or production authority is asserted. |
