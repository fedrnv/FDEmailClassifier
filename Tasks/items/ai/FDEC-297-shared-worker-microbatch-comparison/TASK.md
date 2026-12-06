---
schema: fdtasks-spec/v3
id: FDEC-297
title: "Compare the shared worker with a smaller CPU microbatch"
type: Task
area: ai
component: shared-worker-microbatch-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-282, FDEC-291, FDEC-293, FDEC-294, FDEC-295, FDEC-296]
created_at: 2026-12-06T12:36:45.000Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the existing smaller CPU physical microbatch option in the selected shared Q8 worker on matched invented short and long inputs."]
  packets: ["Verify the protected inputs and actual per-role execution, compare the two worker builds, and independently recount results and resources."]
  independent_acceptance: false
  boundary_reason: "The optimization comparison requires the selected worker, actual microbatch behavior and matched resource and outcome evidence together."
---

# FDEC-297 - Shared worker CPU microbatch comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. FDEC-282 compared the existing opt-in physical microbatch
limit of 512 in separate merged models; FDEC-294 exercised the shared Q8
worker with full physical microbatch only on short invented inputs. Determine
the effect of the existing option in the full shared worker with the exact
selected Q8 base, both authenticated manifest adapters, original prompt,
security heads and calibration. Do not modify weights, adapters, thresholds,
accepted source or existing protected artifacts. No real or historical mail,
training, pruning, CUDA, external service, production deployment, distribution,
FDFiles work or release. A private test is not a real-mail or model-use grant.

Compare baseline full physical microbatch and opt-in 512 on the same 24 invented
FDEC-294 inputs and the same long invented FDEC-282 input, using the full three
roles, CPU, context 2048, two threads, one request attempt and the actual
worker. Reuse a verified matching FDEC-294 short baseline when its inputs and
build identity are established; separately run matched long cases. Establish
actual prompt token counts and the effective native microbatch per relevant
role; report non-causal fallback to full microbatch and any input that exceeds
the usable context. Use an isolated test-only probe and private exact-tuple
guard; default unqualified build must still reject before native decoding.
Build variants from identical checked sources and flags except the opt-in;
check tuple, source, build, input and model lineage before and after each case.
Use synthetic grants and observations only, never treat them as production
authorization. Exercise a relevant technical fixture or reuse identical
verified evidence where applicable before selected-model inference.

Independently assess the bounded operation and recount the protected paired
results, test-only guard, provenance, resource events and terminal proofs.
Use isolated root-private sequential CPU units with private networking,
restricted socket families, no swap, bounded memory, CPU, tasks and time.
Account for every completed result, error, omission, schema, decision change,
startup, latency, peak RSS and cgroup peak/events. Preserve partial or failed
attempts and reconcile them before any changed retry. Report uncontrolled
filesystem cache and verification accounting, actual role execution limits,
and the unresolved FDEC-280 Q8 spam change and FDEC-294 security abstentions.
Do not infer quality, security, capacity, real-mail permission or production
readiness from the small invented set. Publish aggregate observations only;
private model identities, inputs, outputs, vectors and credentials stay on
the authorized VPS.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve unrelated work and accepted history.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Protected scope and actual runtime configuration | Independent scope assessment; authenticated lineage, builds, inputs, native token counts and effective per-role microbatch checks | Two verified matching configurations, guard denial and real role behavior, or a precisely documented bounded failure. |
| AC-02 | Matched full shared worker comparison | Sequential isolated CPU cases using the same invented short and long inputs | Account for every result and resource observation and report differences and limitations without production claims. |
| AC-03 | Independent accounting | Independent recount of retained protected results, provenance, resources and terminal state | Published aggregate is reproducible and uncertainty, cleanup and safety limits are explicit. |
