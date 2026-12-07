---
schema: fdtasks-spec/v3
id: FDEC-313
title: "Measure the combined Q5 adaptive CPU configuration"
type: Task
area: ai
component: q5-adaptive-cpu-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-295, FDEC-297, FDEC-301, FDEC-302, FDEC-305, FDEC-306, FDEC-307, FDEC-312]
created_at: 2026-12-07T00:49:46.497Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the combined selected Q5, small-microbatch and adaptive-context CPU configuration against a matched fixed-context Q5 control."]
  packets: ["Run independently reviewed matched synthetic short and long cases with exact provenance, native path and resource accounting."]
  independent_acceptance: false
  boundary_reason: "The combined optimization needs matched resource, output and retry evidence to be assessed as one configuration."
---

# FDEC-313 - Combined Q5 adaptive CPU comparison

## Goal and scope

The owner prioritizes model optimization before any FDFiles integration,
excluding pruning and CUDA. Earlier FDEC-295 measured selected Q5 at a fixed
2048 context and full microbatch; FDEC-297/302 measured microbatch and adaptive
context on Q8. Those separate results cannot be added to predict their combined
behavior. Compare the exact selected private Q5_K_M base, both authenticated
adapters, original prompt, heads and calibrations using one current source and
binary, full three-role profile, two CPU threads, 512-token physical microbatch,
one attempt and F16 K/V cache. Use independently reviewed synthetic grants and
exact private test-only tuple qualification; production guards remain unchanged.

Compare adaptive 1280-to-2048 with fixed 2048 on the same 24 invented short
inputs from the validated prior corpus, in separate isolated CPU processes.
Exclude the long input from both short-only resource measurements. Separately
compare those modes on the same inventor-created FDEC-302 long input, verified
to overflow 1280 and fit 2048. Check untruncated prepared input, every general
role, security encoder, guard, native decode, per-role outcome and strict
schema; record errors and unrun cases instead of treating fallback as success.
For short cases verify no retry. For the long adaptive case observe the exact
context-limit, small-context release, larger open, complete retry and small
context restoration. Compare every paired full result and security field;
report source/build binding, memory accounting, process RSS and cgroup peak and
events, preparation, startup, request latency and reopen/restore costs.
Record actual cache, flash and microbatch settings. Prior measurements are
historical references, not controlled baselines; do not add their percentages.

Independently review the limited data and authority scope before selected-model
inference and independently recount protected source, build, cases, output and
resource evidence. Revalidate exact private lineage, original inputs, source,
guard and corpus before and after each case. Test default denial and positive
technical Q5 guard/native behavior, adaptive failure/cancellation, teardown and
the changed diagnostics on random fixtures first. Execute one root-private,
bounded CPU stage at a time on the authorized VPS with private networking,
restricted sockets, no swap, at most two CPUs, 9 GiB memory, 128 tasks, core
dumps disabled and bounded runtime. Preserve and reconcile partial or uncertain
launches before recovery. Publish aggregate evidence only; never publish weights,
private model identities, inputs, outputs, vectors, credentials or email bodies.

No real or historical mail, training, calibration or threshold change, pruning,
CUDA, model redistribution, deployment, FDFiles integration or release. A
small invented corpus and test grants do not establish accuracy, protection,
current rights or production capacity. FDEC-280's Q8 unknown-to-clear change,
Q4 phishing changes and absent positive security findings remain open. The
separate FDEC-305 Q8 K/V option remains disabled by default; do not assume its
memory/latency effects carry over to Q5.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Diagnostic overlays are restricted to a separate private copy;
accepted production source and protected prior evidence are never modified.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, source and model | Independent scope review; checked model/source/guard identities and random technical preflight | Exact bounded inputs and actual Q5 feature path without production authorization. |
| AC-02 | Matched short and adaptive long cases | Four sequential isolated private units with same binary and invented inputs | Account for every role, output, retry/restoration, latency and resource measurement without truncation or unsupported equivalence claims. |
| AC-03 | Independent accounting | Independent recount of source, protected outputs, phase transitions and terminal/resource evidence | Reproducible aggregates, explicit limitations and no private data in Git. |
