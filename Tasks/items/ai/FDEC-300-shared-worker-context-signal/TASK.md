---
schema: fdtasks-spec/v3
id: FDEC-300
title: "Carry native context exhaustion through the shared worker"
type: Task
area: ai
component: shared-worker-context-signal
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-299]
created_at: 2026-12-06T15:13:07.655Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Expose an exact native context exhaustion diagnostic to an opt-in internal shared-worker caller."]
  packets: ["Connect strict general and security operations through retained session checks and request-scoped worker response with compatible legacy behavior."]
  independent_acceptance: false
  boundary_reason: "The internal diagnostic is usable only when both general and security roles propagate it safely through the worker."
---

# FDEC-300 - Shared worker context signal

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. FDEC-298 showed that fixed small contexts can fail on long
inputs; FDEC-299 added a precise opt-in general classifier signal. Make a
crate-private, opt-in shared worker request return a distinct native context
exhaustion diagnostic for enabled general and security roles, preserving the
existing public and legacy worker behavior. General guard, tokenizer and
reserve failures and security guard and encoder failures are covered. Stop
the entire strict request on such a failure: never publish partial general or
security results, infer a context error from fallback, or silently truncate.

Only actual `InferenceError::ContextLimit` qualifies. Byte or descriptor
limits, invalid or unsafe input, unavailable models, malformed output,
verification failures and cancellation/deadline must not become context errors.
A stop observed before result delivery takes precedence. Preserve role binding,
snapshot lifetime, signed pre- and post-observation checks on successful work,
PID, quotas, final recheck and invalidation on errors and panic. An operation
failure occurs before its after-check; its diagnostic is not proof of fresh
authority or permission to retry. No automatic retry or authorization change.

Use local synthetic models, mock observations and, where needed, the existing
random technical Linux CPU fixtures and synthetic signed grants. Verify the
strict caller and legacy caller with mixed requests, all nonempty role profiles,
missing/changed observations, both context and non-context errors, cancellation
and deadlines, security-only route, and unchanged F16/public behavior. Exercise
the actual feature-gated native worker rather than inferring it from a mock.
Independently review the lifecycle and result boundary. No real mail, trained
weights, model distribution, model rights grant, deployment or release is
included. Preserve accepted history and unrelated files.

Allowed paths: crates/core/src/classifier, crates/core/src/inference,
crates/core/src/models/selected, crates/core/src/runtime, this task's
scripts/evidence/events and its first closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Strict general and security operations | Synthetic mocks for each native operation, role and failure class | Only actual context errors return the diagnostic; stop and ordinary failures remain distinct, with no partial result. |
| AC-02 | Request-scoped transport and lifecycle | Synthetic worker routes, mixed legacy/strict requests, all profiles, changed observations, errors, cancel and deadline | Diagnostic reaches its own opt-in caller, failed sessions invalidate observations and never bypass authorization; legacy behavior is unchanged. |
| AC-03 | Native and compatibility boundary | Feature-gated Linux CPU synthetic worker, focused legacy tests and independent review | Real worker path and public/F16 compatibility are exercised without real mail, retries, production admission or accuracy claims. |
