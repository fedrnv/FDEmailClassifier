---
schema: fdtasks-spec/v3
id: FDEC-293
title: "Run the quantized shared model through the internal worker"
type: Task
area: ai
component: quantized-shared-worker
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-288, FDEC-289, FDEC-290, FDEC-291, FDEC-292]
created_at: 2026-12-06T07:17:55.902Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Execute the selected quantized shared route through a bounded internal CPU worker for every nonempty role profile."]
  packets: ["Connect the scoped shared session, verified security components and fresh synthetic observations to the worker queue with cancellation, resource ownership and direct compatibility checks."]
  independent_acceptance: false
  boundary_reason: "The shared worker is usable only when role routing, retained components, observation checks and lifecycle safety work together."
---

# FDEC-293 - Quantized shared worker

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. Connect the FDEC-292 shared Q8 session to a bounded internal
CPU worker that runs the selected general and security route for all seven
nonempty role subsets. Construct and keep the non-Send native session within its
worker thread; retain its prepared candidate, snapshot budget, host guard and
runtime permits until native teardown even during timeout or cancellation.
Bind security heads, calibrations and language to the same retained signed
candidate and preserve the existing selected route's fallback and partial-profile
semantics. The worker must request separate bounded owned signed observations
from its host before and after each role operation and after the full request;
a changed, missing, expired or revoked observation rejects the entire result.
Make startup cancellation cooperative and prevent releasing quota while native
startup is still active. An observation's trust, freshness and rollback floor
remain host duties, and point-in-time checks do not replace publication fencing.

The existing execution binding identifies the original merged model, not its
quantized derivative. Do not construct or expose that binding for this route or
allow its legacy bound-result API to misidentify a derivative. Keep the new
entry point internal; use synthetic host observations for tests and do not enable
real-mail use or a public production admission path. Preserve the existing F16
worker, profiles, guards and public behavior. No pruning, CUDA, real mail,
model distribution, production service, FDFiles work or accuracy claim.

Use Linux CPU and hash-checked random technical Q8 fixtures with nonzero
synthetic adapters and separately signed synthetic observations. Check every
role profile, prompt/security binding, missing role and default-deny, cancellation,
queue and quota behavior, startup timeout, fresh observation failure at each
boundary, result identity isolation, and original F16 compatibility. Independently
review the security and lifecycle boundary. The synthetic 1,024-feature model
and adapters from FDEC-292 are technical fixtures, not quality evidence.

Allowed paths: crates/core/src/runtime, crates/core/src/models/selected,
crates/core/src/inference if needed, this task's evidence/events and its first
closure version request. Preserve unrelated work and accepted records.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Shared selected route | Linux synthetic worker and all seven profiles | General, security and partial results use the correct retained role and components through one shared base. |
| AC-02 | Freshness and ownership | Synthetic observation changes, denial, queue/cancel/timeout, fork and quota tests | Incomplete or stale work is rejected and resources outlive native work; no legacy derivative identity claim is exposed. |
| AC-03 | Compatibility and review | Original F16 tests, non-synthetic build, focused boundary checks and independent review | Existing public behavior remains unchanged; no real-mail authority or model quality is inferred. |
