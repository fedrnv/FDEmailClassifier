---
schema: fdtasks-spec/v3
id: FDEC-278
title: "Compare guarded baseline and accelerated CPU inference"
type: Task
area: ai
component: guarded-cpu-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-274, FDEC-275, FDEC-277]
created_at: 2026-12-05T20:50:37.251Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure matched baseline and accelerated guarded CPU inference on the original private provider using artificial inputs."]
  packets: ["Compare isolated normal-runtime builds with the same verified model, prompt, artificial inputs and resource limits."]
  independent_acceptance: false
  boundary_reason: "Timing is interpretable only with matched inputs, backend identity, guard behavior and explicit isolation."
---

# FDEC-278 - Guarded CPU inference comparison

## Goal and scope

The owner prioritizes non-pruning model optimization before integration. Compare
normal baseline and explicitly accelerated FDEC-275 Python CPU release builds
from the same current source, using the original selected provider 833 F16 and
its authenticated prompt, a synthetic manifest and test-only issuer. Exercise
normal guarded SDK classification with the same two artificial inputs and one
model role in each isolated case. Record complete successes, invalid outputs,
timeouts and other failures honestly. Measure per-request elapsed time, startup
and cgroup memory, not throughput or real-mail accuracy.

Record a scoped assessment and separate technical rights review before testing.
Verify model, prompt, inputs, source and normal backend identities before and
after. A test issuer is not a real-use grant. Use only the authorized VPS,
root-private files, sequential CPU-only units with bounded memory, no swap,
private networking and denied sockets. No actual or historical email, model
output publication, production-guard changes, public weights, pruning, CUDA,
deployment, release or FDFiles integration. No unchanged functional failure
is retried. Keep private detailed results and disclose cache and sample limits.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. No production source changes.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, identity and CPU builds | Record scoped assessment and independent review, verify artifacts and source, build both release features and check their native configuration | Same source, original private model and prompt, no synthetic exports or production guard changes; test authority clearly marked. |
| AC-02 | Matched isolated CPU inference | Test two invented inputs using both normal guarded runtimes in separately bounded units, recording success or exact failure and elapsed time | Paired guarded-runtime observations without real email or external access. |
| AC-03 | Aggregation and input preservation | Independently recompute from protected observations, reverify model, prompt and source identities | Accurate summary including failures and single-sample limitations; originals unchanged and no quality or service claim. |
