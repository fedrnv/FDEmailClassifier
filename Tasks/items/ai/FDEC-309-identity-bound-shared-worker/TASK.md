---
schema: fdtasks-spec/v3
id: FDEC-309
title: "Recheck the quantized identity throughout shared worker execution"
type: Task
area: ai
component: identity-bound-shared-worker
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-306, FDEC-308]
created_at: 2026-12-06T22:25:50.192Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Fence shared worker startup, adaptive reopening and request delivery with the same internal derivative identity."]
  packets: ["Retain one worker identity and require fresh paired rechecks across native session opens and final request checks."]
  independent_acceptance: false
  boundary_reason: "An identity fence is incomplete if a reopened session or a request can bypass it."
---

# FDEC-309 - Identity-bound quantized shared worker

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. The shared quantized worker currently performs signed-use
checks but does not apply the opaque exact derivative identity from FDEC-308.
Capture that identity from a fresh trusted paired observation in the worker at
startup; recheck it against the retained candidate after native opening before
reporting readiness. Keep the identity private to the worker and require the
same identity and fresh paired observations around every adaptive context
reopen and before a complete request result leaves the worker. Retain the
existing request-wide status anchor, monotonic clock/floor checks, cancellation
and deadline precedence, partial-result rejection and teardown ownership.
Identity failures must not be reported as native context exhaustion or trigger
an adaptive retry. Preserve fixed and all seven role profiles, ordinary direct
native callers, and legacy shared result/receipt denial.

Host trust, issuer, clock, antirollback, input permission, lease, cancellation
and atomic publication remain external obligations. This worker-local point in
time fence is not a public receipt, result-to-input binding, model admission,
rights decision or permission to publish. Do not expose hashes, paths or model
handles; do not convert the derivative identity to the legacy F16 binding.
No live or historical mail, trained weights, rights decision, threshold change,
distribution, FDFiles work or release. Use only synthetic signed records and
technical CPU fixtures. No pruning, CUDA or hosted acceptance tests.

Verify normal and adaptive startup/reopen, retained identity mismatch and both
signed-use revocations at the relevant boundaries, status changes, all profiles,
cancel/timeout and teardown, result suppression, unchanged legacy receipt
denial, and a normal non-synthetic shared build. Use narrow unit tests plus
selected actual technical native worker tests on the authorized Linux CPU VPS.
Obtain independent engineering review. Exact fixture evidence must distinguish
the technical model from trained-model quality or runtime capacity.

Allowed paths: `crates/core/src/models/selected`,
`crates/core/src/runtime/selected`, this task's scripts, evidence and events,
and its first closure version request. Preserve accepted history and all
private weights, messages, hashes and credentials.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Identity-bound startup and reopens | Synthetic signed worker/native checks for fixed and adaptive sessions | Same exact worker identity is rechecked on fresh paired observations before ready and after every reopen. |
| AC-02 | Request and failure isolation | Final check, mismatch, revocation, status, cancellation, timeout, quota and all profiles | Identity or current-observation failure suppresses the complete result and cannot trigger context retry; resources remain owned until teardown. |
| AC-03 | Compatibility and review | Existing worker checks, legacy receipt denial, ordinary non-synthetic shared build and independent review | Existing public APIs and direct native behavior remain compatible; no public receipt, rights or release claim. |
