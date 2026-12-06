---
schema: fdtasks-spec/v3
id: FDEC-298
title: "Compare a smaller shared worker context"
type: Task
area: ai
component: shared-worker-context-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-291, FDEC-293, FDEC-294, FDEC-297]
created_at: 2026-12-06T13:33:20.000Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the selected shared Q8 worker at context 1280 against its matched 2048 baseline, including explicit long-input behavior."]
  packets: ["Verify the protected inputs and route diagnostics, run the smaller-context worker, and independently compare results, limits and resources."]
  independent_acceptance: false
  boundary_reason: "A smaller context is useful only with measured memory, paired results and explicit oversized-input behavior."
---

# FDEC-298 - Shared worker context comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. Measure context 1280 in the selected shared Q8 CPU worker
with the existing opt-in 512-token physical microbatch, both authenticated
manifest adapters, the base encoder, original prompt, security heads and
calibration. Compare against the retained FDEC-297 2048-token small-microbatch
worker on the identical 24 invented short inputs and one invented long input.
Read-only inspection of the retained native diagnostics found all 24 short
provider prompts plus the 512-token output reserve exceed 1024 but fit 1280.
This is a corpus-specific observation, not a general fit guarantee.

Use the verified FDEC-297 test-only source, code and protected lineage as the
baseline. A separately built private diagnostic may change only the context
setting and narrowly scoped test-only route/limit observations; do not alter
accepted production source, weights, prompt, thresholds or security logic.
Verify exact original and derivative lineage, models, source, builds, corpus,
private tuple guard and synthetic authority before and after each case. Retain
default guard denial and validate actual native execution and context limits.
Distinguish prompt-tokenization overflow from a prompt that fits while its
512-token output reserve does not: existing code can reject the former or
route the latter through provider fallback. Instrument role-level attempt and
outcome as needed without recording input text or vectors. Do not infer that a
classified result means both providers and security features completed.
Check the inclusive generation-reserve and tokenizer boundaries on random
technical fixtures, including 768/769 plus 512 and 1280/1281 tokens.
Verify that preprocessing never silently truncates the long invented input;
record the actual result, attempted roles and security behavior even if it is
an error or abstention. Do not weaken security to make a case pass.

Use only a private authorized Linux CPU VPS, root-private synthetic grants and
invented inputs; no training, real/historical mail, CUDA, pruning, public
weights, deployment, external service, FDFiles work or release. Run one bounded
isolated unit at a time with private networking, restricted socket families,
9 GiB memory, no swap, at most two CPUs, 128 tasks and a bounded runtime.
Reconcile failed or uncertain attempts instead of blind retries. Record all
results, errors, route/guard limitations, per-role token and context outcomes,
latency, process RSS and cgroup peak/events. Reuse earlier verified technical
evidence only when its exact inputs and executable identity match; otherwise
exercise a random technical model before selected-model inference.

Independently assess the bounded scope and recount protected paired results
and provenance. Publish only aggregate observations, never private identities,
individual examples/results, vectors or credentials. Uncontrolled cache and
verification accounting limit resource comparisons. A small invented sample
cannot establish quality, security, rights, real-mail permission or production
capacity. Preserve unresolved FDEC-280 Q8 decision changes and FDEC-297
security abstentions. Preserve all unrelated files and accepted history.

Allowed paths: this task's scripts, evidence and events and its first closure
version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Protected source and route scope | Independent scope review; checked model/source/build identities, guard and role-level diagnostic controls | Exact matched input and configuration or an honestly documented bounded failure; no hidden production authorization. |
| AC-02 | Short and oversized invented inputs | Isolated 1280-context worker; paired comparison with FDEC-297 at 2048 | Account for every output, role/limit outcome, error, timing and memory observation without silent truncation or safety claims. |
| AC-03 | Independent accounting | Independent recount of protected provenance, results and terminal/resource evidence | Reproducible aggregates and explicit fallback, context, security and cache limitations. |
