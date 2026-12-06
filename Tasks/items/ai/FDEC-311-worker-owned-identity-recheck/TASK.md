---
schema: fdtasks-spec/v3
id: FDEC-311
title: "Recheck a bound quantized result without duplicating model weights"
type: Task
area: ai
component: worker-owned-identity-recheck
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-309, FDEC-310]
created_at: 2026-12-06T23:27:11.511Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Recheck a bound result against the same worker's retained model without a second snapshot."]
  packets: ["Run a bounded cancellable identity-recheck command on the owning worker with fresh paired observations."]
  independent_acceptance: false
  boundary_reason: "The memory saving is usable only with bounded, fresh and failure-closed worker verification."
---

# FDEC-311 - Worker-owned identity recheck

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. FDEC-310 can compare a bound result against another retained
candidate, but preparing a second sealed model consumes extra memory and quota.
Add a crate-private bounded request that rechecks a receipt-bound quantized
result on the same live shared worker and its existing retained candidate,
without a new model snapshot, native session, thread, permit or inference.

Use the worker's existing bounded FIFO and a dedicated response type, deadline
and cancellation control. Check process origin before touching inherited queues
and require the result's opaque identity to belong to that same worker before
touching its candidate; a different worker must fail without invalidating the
healthy worker. For a matching identity, obtain fresh paired signed observations
from the host source before and after the check, keep one status anchor and
monotonic clock/floor for this recheck, and invoke the existing
`recheck_identity` on the retained session. An updated valid status between
commands may advance. Check cancellation, timeout and shutdown around callbacks,
verification and response. Busy, stopped, disconnected, wrong-worker, invalid,
revoked or changed observations must not produce a successful recheck. A host
source blocked in a callback cannot be forcibly interrupted: keep the native
session, guard and permits until the worker actually exits.

The answer is a point-in-time comparison, not issuer trust, input permission,
current rights, lease or atomic publication authorization. The host still owns
clock, antirollback across requests, consent, cancellation and publication.
Do not expose identity fields, hashes, paths, native handles or unbound result
constructors. No public API, real or historical mail, trained weights, rights
decision, threshold change, distribution, FDFiles work or release. No pruning,
CUDA or hosted acceptance tests. Use only synthetic signed data and technical
CPU fixtures; do not log message content or private model identities.

Test all seven role profiles, matching and foreign workers including identical
model bytes, both grant revocations, status advance/change, stale/invalid
observations, bounded queue, cancellation and deadline while queued or during a
blocked source, shutdown/teardown, adaptive reopen, F16/legacy rejection and
same-process/fork boundaries. Verify no added snapshots, native opens, permits
or inference on a technical worker; do not infer service RSS from quota alone.
Run focused Linux CPU tests, existing directly affected runtime compatibility,
ordinary non-synthetic shared build and independent engineering review.

Allowed paths: `crates/core/src/runtime/selected.rs`,
`crates/core/src/runtime/selected`, `crates/core/src/models/selected`, this
task's scripts, evidence and events and its first closure version request.
Preserve accepted history and all private weights, messages and credentials.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Same-worker fresh recheck | Technical worker, all profiles, two paired observations and resource counters | Correct bound result rechecks without another snapshot, native open, thread or permit. |
| AC-02 | Isolation and lifecycle | Foreign worker, revocation, status, queue, cancel, timeout, shutdown, adaptive and fork cases | Invalid or stale attempts fail closed without contaminating a healthy foreign worker; resources persist until teardown. |
| AC-03 | Compatibility and review | F16/legacy rejection, focused existing tests, normal build and independent review | Existing classification, receipt and public interfaces remain compatible; no production authority is asserted. |
