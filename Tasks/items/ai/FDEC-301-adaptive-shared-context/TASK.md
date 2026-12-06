---
schema: fdtasks-spec/v3
id: FDEC-301
title: "Run the shared worker with bounded adaptive context"
type: Task
area: ai
component: adaptive-shared-context
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-298, FDEC-300]
created_at: 2026-12-06T15:46:07.317Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Use a smaller shared CPU context and safely retry once with a larger context when an operation exceeds it."]
  packets: ["Add an opt-in bounded adaptive worker that retains authorization, deadlines and resource ownership across a complete retry and restoration."]
  independent_acceptance: false
  boundary_reason: "The smaller context is usable for long inputs only when retry, authorization and return to the smaller state work together."
---

# FDEC-301 - Adaptive shared context

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. Add an opt-in internal shared CPU worker configuration with a
small and a larger bounded context; preserve the existing fixed-context worker
and public interfaces. Start in the small context. Only an exact FDEC-300 native
context-exhaustion signal may trigger a single retry of the entire request in
the larger context. Never expose a partial first attempt or silently truncate.
Preserve the same input, settings, profile, bundle, control and absolute deadline.
A second context failure returns a diagnostic without another retry; all other
errors, unsafe input, authorization failures, cancellation and timeout must
never trigger retry.

Use one per-request observation chain for both attempts and reopen boundaries,
with the same status digest and nondecreasing time and revision floor. Before and
after reopening, obtain and cryptographically recheck fresh independently trusted
observations. Preserve existing per-role before/after and final checks, signed
scope, fail-closed invalidation, resource permits, host guard and queue bounds.
Close the old native session before opening another; do not hold duplicate
models. Restore the small session before processing the next job, with fresh
checks; if restoration cannot safely complete, terminate the worker and release
resources only after native work exits. Cancellation, timeout and shutdown cannot
interrupt every native load; do not release ownership early or promise otherwise.
The existing budget controls sessions and threads, not memory; callers retain
responsibility for a worst-case memory quota. Changing context does not remove
security's independent token limit or a prompt descriptor limit.

Use synthetic CPU fixtures and signed synthetic observations to compare small
success and large retry with a single larger-context reference across profiles,
checking queue, status changes, revocation, rollback, cancellation, deadline,
second overflow, load failures and ownership. Exercise the actual feature-gated
native worker and verify no overlapping native owners and return to small mode.
Measure or explicitly bound synthetic resource behavior without generalizing it
into production capacity or accuracy. Review independently. Preserve the FDEC-280
Q8 security-difference finding and earlier quality/rights limitations. No real
mail, trained weights, model distribution, production service, FDFiles work or
release is authorized by this task.

Allowed paths: crates/core/src/runtime, crates/core/src/models/selected tests,
this task's scripts/evidence/events and its first closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Small success and exact bounded retry | Synthetic worker across profiles and longer inputs versus fixed large reference | Small requests use the small context; one exact overflow retries the whole input at large context and then restores small; no duplicate model owner or partial output. |
| AC-02 | Authority and failure boundaries | Synthetic changed/revoked/rolled-back observations, other errors, cancellation/deadline, load failure and queued work | No unsafe retry or stale/partial result; failed restore stops the worker and permits remain held through native teardown. |
| AC-03 | Compatibility and resources | Actual Linux CPU feature-gated native worker, lifecycle counters, targeted legacy tests and independent review | Existing fixed worker and public behavior remain unchanged; report measured or bounded resources and reload cost without production quality/capacity claims. |
