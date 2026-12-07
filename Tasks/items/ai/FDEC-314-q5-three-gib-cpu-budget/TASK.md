---
schema: fdtasks-spec/v3
id: FDEC-314
title: "Measure the selected Q5 CPU worker under a 3 GiB memory limit"
type: Task
area: ai
component: q5-three-gib-cpu-budget
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-295, FDEC-301, FDEC-312, FDEC-313]
created_at: 2026-12-07T06:30:50.000Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the selected optimized Q5 adaptive CPU worker under a 3 GiB cgroup limit against its retained matched baseline."]
  packets: ["Run and independently account for the bounded short and long invented cases and their resource pressure."]
  independent_acceptance: false
  boundary_reason: "The memory limit is useful only when the actual worker paths, outputs and resource pressure are accounted together."
---

# FDEC-314 - Selected Q5 worker under a 3 GiB limit

## Goal and scope

The owner prioritizes model optimization before integration, excluding pruning
and CUDA. FDEC-313 used a 9 GiB cgroup limit; its adaptive long case reached a
6,802,599,936-byte cgroup peak including verification and file cache. That peak
does not determine whether reclaim can keep the worker inside a smaller limit.
Measure the exact FDEC-313 selected private Q5_K_M base, adapters, prompts,
heads, calibration, test-only guard, diagnostic binary and invented inputs
with the adaptive 1280-to-2048 context, all three roles, 512-token physical
microbatch, F16 K/V, two CPU threads and one attempt. Compare with the retained
FDEC-313 adaptive short and long cases; do not generate or modify model weights.

Run the 24 short inputs and the same long input in separate root-private CPU
units on the authorized VPS, sequentially, with `MemoryMax=3221225472` bytes,
zero swap, at most two CPUs, bounded task count, disabled core dumps, private
networking, restricted sockets, null public output and bounded runtime. Keep
source, guard, build, lineage, invented inputs and synthetic observations
verified before and after each case; the limited unit includes its verification
work. Do not drop global caches, alter other services or suppress checks to
improve the result. Record the observed memory peak, anonymous/file/shmem
accounting when available, pressure and `memory.events` including `max`,
`oom` and `oom_kill`; a nonzero `max` is pressure, not by itself an OOM.

Account for every result, missing or unfinished request, role, guard, native
decode, fallback, strict schema, context retry/restoration and elapsed time.
Compare all completed short results and security fields structurally to the
matching FDEC-313 cases. Retain the single long output, equality and security
details only in the protected record. An OOM, timeout or inability to complete
is a valid measured negative result, never a successful classification or an
automatic reason to retry an unchanged case. Preserve and reconcile partial or
uncertain work before any changed recovery. Test the new limit, accounting and
failure paths on synthetic fixtures before selected-model execution, and have
a separate reviewer check scope and the aggregate.

Report CPU and cgroup conditions, baseline comparability, cold/warm-cache
limitations and any pressure or failures. A 3 GiB worker unit on a 15 GiB host
is not proof that a 4 GiB VPS, a concurrent service or FDFiles can run safely;
the small invented sample does not establish accuracy, protection, current
rights or production capacity. Previous Q4 and Q8 security drift and absence
of positive security decisions remain open.

No real or historical mail, training, calibration or threshold change,
pruning, CUDA, model redistribution, deployment, FDFiles integration or
release. Do not publish private model identities, hashes, inputs, individual
outputs, vectors, credentials or email bodies. Preserve the FDEC-313 evidence
and original artifacts; no previously denied cleanup is authorized.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Existing task code and protected artifacts are read-only.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope and retained baseline | Review synthetic scope, source/build/corpus bindings and synthetic 3 GiB failure/accounting controls | Exact retained inputs and bounded execution are verified without production authority. |
| AC-02 | Capped short and long cases | Two sequential isolated units with the specified cgroup and matched input/binary | Every completed, failed or unrun case, pressure counter, role, trace and resource measurement is accounted without silent retry. |
| AC-03 | Comparison and independent review | Compare retained FDEC-313 outputs and resources; separately review aggregate and terminal evidence | Reproducible privacy-preserving results and explicit limits, even when the cap is insufficient. |
