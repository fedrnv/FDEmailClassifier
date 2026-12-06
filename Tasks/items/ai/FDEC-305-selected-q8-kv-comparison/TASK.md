---
schema: fdtasks-spec/v3
id: FDEC-305
title: "Compare selected CPU Q8 KV cache"
type: Task
area: ai
component: selected-q8-kv-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-302, FDEC-304]
created_at: 2026-12-06T19:42:42.748Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure selected Q8 worker output and resource differences with the opt-in Q8 KV cache."]
  packets: ["Verify the protected selected inputs and compare matched fixed-context CPU cases with F16 versus Q8 KV and independently account for the results."]
  independent_acceptance: false
  boundary_reason: "The cache choice needs paired model, security and resource observations under the same protected provenance."
---

# FDEC-305 - Selected CPU Q8 KV cache comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. On the authorized CPU VPS, compare the selected shared Q8
weight base, both authenticated adapters, original prompts, security heads and
calibration with F16 K/V cache versus the FDEC-304 opt-in Q8 K/V cache and
required Flash Attention. These are distinct from the existing Q8 model weights.
Use identical published source, instrumentation, model, profile 7, fixed 2048
context, two CPU threads, 512-token physical microbatch, one attempt and same
24 invented short inputs plus one invented long input. Run short-only and long
cases separately for each configuration so the long case does not affect the
short-only peak. Both cache and Flash Attention change together; do not attribute
an observed difference to either in isolation.

Independently assess the bounded scope, revalidate protected model/adapter and
prompt lineage, guards, source, builds and corpus before and after each case.
Use test-only signed grants and observations, not live model-use authority.
Verify actual effective cache type and attention for each of the three contexts,
actual native decode and guard execution without a stub, unchanged prepared
input, no truncation, independent security route and strict schema. Account for
every provider outcome, fallback, error, timeout, unrun input, owner teardown,
resource event and result; never treat an omitted attempt or unknown security
state as a successful safety decision. A default Q8-feature build must deny the
private selected tuples before decoding; test-only instrumentation and identities
must not enter an ordinary build. Exercise the private probe on random technical
fixtures before selected inference.

Report paired full outputs, fields and security transitions without publishing
individual inputs, results, vectors, model identities, weights or credentials.
Report startup, timings, process RSS/high-water, cgroup peak/events and relevant
cache/order limitations. Independently recount protected evidence. Run one
root-private CPU unit at a time with private network, restricted sockets, 9 GiB
maximum, no swap, at most two CPUs, 128 tasks, core dumps disabled and bounded
runtime. Preserve and reconcile failed or uncertain attempts before any recovery.
No real or historical mail, training, model distribution, production service,
FDFiles work or release. The invented cases are not independently validated
labels and cannot establish accuracy, protection, current rights or service
capacity. Preserve the earlier Q8/Q4 security-decision differences.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Diagnostic overlays are restricted to a separate private
source copy; preserve accepted product source and all earlier evidence.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Protected provenance and effective cache | Independent scope assessment, lineage/source/guard checks, random technical preflight and default denial | Exact bounded inputs and actual cache/attention modes are established without granting production authority. |
| AC-02 | Matched short and long cases | Separate isolated F16-KV and Q8-KV CPU units for same invented inputs | Every role, result and resource event is accounted for, with no silent truncation, fallback or false equivalence claim. |
| AC-03 | Independent accounting | Independent recount of source, protected outputs, mode traces and resource evidence | Reproducible privacy-preserving aggregates and explicit accuracy/rights limits. |
