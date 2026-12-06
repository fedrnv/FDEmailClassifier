---
schema: fdtasks-spec/v3
id: FDEC-302
title: "Measure adaptive context with the selected Q8 worker"
type: Task
area: ai
component: selected-adaptive-context-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-297, FDEC-298, FDEC-300, FDEC-301]
created_at: 2026-12-06T16:17:46.408Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure selected Q8 shared-worker context savings and adaptive long-input behavior on matched invented inputs."]
  packets: ["Run independently reviewed, isolated matched short-only and adaptive-long comparisons with actual native execution and protected evidence."]
  independent_acceptance: false
  boundary_reason: "The context optimization can be assessed only with matched resource, output and long-input retry observations."
---

# FDEC-302 - Selected adaptive context comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. Measure the selected Q8 shared CPU worker, both authenticated
manifest adapters and the security encoder, using the FDEC-301 adaptive path.
On the authorized private Linux VPS, use the same source candidate and binary,
512-token physical microbatch, two threads, one generation attempt, original
prompts, security heads and calibration. Compare fixed contexts 1280 and 2048
on exactly the same 24 invented short inputs, excluding the long input from
both memory measurements. Separately compare the same invented long input in
adaptive 1280-to-2048 mode and fixed 2048 mode. FDEC-298 prior results are
historical references, not proof for the new source or binary.

Use the explicit FDEC-301 `start_shared_adaptive` and
`submit_context_checked` path. Verify unchanged prepared text, no truncation,
actual native generation without a stub, both provider outcomes and independent
security execution, guards, exact overflow, larger retry, restoration to the
small context and resource teardown. A valid final classification does not
alone prove each role ran or establish safety. Distinguish provider fallback,
abort, oversized inputs and failed restoration; retain failures honestly. Use
synthetic signed observations and preserve the signed status chain, request
deadline, quotas and fail-closed behavior. Default build must deny the selected
private tuple. Resource measurements separately report process RSS/high-water,
cgroup peak/events, startup, per-request time and adaptive reopen/restore cost;
filesystem cache and verification remain possible confounders.

Independently review the limited data/authority scope and independently recount
protected source, build, cases, outputs and resource evidence. Revalidate exact
protected lineage, guards, corpus and source identities before and after each
case. Exercise the changed probe and relevant adaptive worker boundaries on
random technical fixtures before selected-model inference. Run one root-private
CPU unit at a time with private networking, restricted address families, 9 GiB
memory, no swap, at most two CPUs, 128 tasks, core dumps disabled and bounded
runtime. Reconcile failed/uncertain launches before recovery. No real/historical
mail, training, weights distribution, CUDA, pruning, public service, FDFiles
integration or release. Publish only verified aggregates, never individual
inputs, outputs, vectors, private model identities, keys or credentials.

Results do not establish model quality, safety, rights or production capacity.
FDEC-280 Q8 decision changes and earlier Q4/positive-security limitations remain
open. Preserve accepted history and unrelated files.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Diagnostic overlays are restricted to a separate private copy;
accepted production source and protected prior evidence are never modified.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, source and model | Independent scope review; checked model/source/guard identities and random technical preflight | Exact authorized bounded inputs and actual feature path, no hidden production authorization. |
| AC-02 | Matched short and adaptive long cases | Four sequential isolated private units with same binary and invented inputs | Account for every role, output, retry/restoration, latency and resource measurement without truncation or false equivalence claims. |
| AC-03 | Independent accounting | Independent recount of source, protected outputs, phase transitions and terminal/resource evidence | Reproducible aggregates, explicit limitations and no private data in Git. |
