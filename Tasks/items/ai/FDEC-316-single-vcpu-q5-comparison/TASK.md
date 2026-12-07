---
schema: fdtasks-spec/v3
id: FDEC-316
title: "Measure selected Q5 CPU profiles with one vCPU"
type: Task
area: ai
component: single-vcpu-q5-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-313, FDEC-314, FDEC-315]
created_at: 2026-12-07T12:57:00.000Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure whether the existing selected Q5 configurations can execute on one bounded CPU and compare their outputs and resource costs with the retained two-CPU observations."]
  packets: ["Qualify and run one-CPU invented-input profiles and independently account for their paired outputs and resource measurements."]
  independent_acceptance: false
  boundary_reason: "CPU feasibility, output differences and resource cost must be interpreted together before choosing a service configuration."
---

# FDEC-316 - Selected Q5 profiles with one vCPU

## Goal and scope

The owner prioritizes model optimization and lower resource costs before
FDFiles integration, excluding pruning and CUDA. FDEC-315 measured seven Q5
Python profiles using two threads and a two-CPU quota. The API already permits
one thread, but the selected Q5 has not been measured under a one-CPU quota.
Determine whether one bounded CPU is a viable technical option and quantify its
latency, memory, CPU time and output differences relative to retained two-CPU
observations. This is a measurement, not an assertion of improvement, quality
or suitability for a particular commercial VPS.

Use the FDEC-315 private selected Q5 base, adapters, prompt, heads, calibration,
installed diagnostic interface and invented short corpus; do not modify their
accepted files. Independently assess this bounded selected-model operation and
revalidate their protected lineage and the current source, build and wheel
before use. Qualify new or changed harness and launcher behavior with random
or synthetic-only fixtures, including failure, partial accounting and guard
denial, before selected inference. Test-only observations do not constitute a
current-use grant. Never publish model identities, weights, credentials,
message text, individual results or vectors.

Run the full three-role profile and the first-general-plus-security profile on
the same 24 invented short inputs as FDEC-315, sequentially in separate bounded
processes, with one CPU quota, one inference thread, adaptive 1280-to-2048
context, F16 K/V and the 512-token physical microbatch. Also run the retained
invented long input once with the full profile under the same one-CPU settings
and compare its resource behavior with the FDEC-314 long observation. Use a
3 GiB memory cap, no swap, private networking, restricted sockets, root-private
artifacts, disabled core dumps and bounded startup, request and unit runtimes.
Account for every request, role, error, retry, fallback, unrun input and terminal
state; preserve partial failures and never silently rerun an unchanged case.

Compare paired short outputs with the corresponding FDEC-315 two-CPU results,
including security fields without turning unknown into clear. Report elapsed,
median and tail request latency, user/system CPU time, process RSS, cgroup
peak, memory pressure and max/OOM events; distinguish cache and memory-limit
effects. Compare the one long observation without publishing its result. A
separate reviewer must independently check scope, aggregate accounting and
limitations. Do not infer detection effectiveness or accuracy from invented
inputs. No model training, calibration or threshold change, real or historical
mail, public model distribution, FDFiles work, deployment or release is in
scope. Prior Q4/Q8 security drift, no positive security findings and incomplete
production authority remain open.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve prior evidence, original artifacts and unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, lineage and safe one-CPU harness | Independent scope review; exact selected inputs and installed wheel; synthetic positive, failure and default-denial controls | Bounded CPU and current identities are checked without treating test authority as a production grant. |
| AC-02 | One-CPU selected profiles and long input | Sequential isolated short and long cases with one CPU and complete accounting | All selected paths and any failures, missing work, timeouts and resource observations are accounted for. |
| AC-03 | Comparison and independent review | Compare paired short outputs and prior long resources; independently recount aggregate evidence | Output differences, CPU/memory tradeoffs and measurement limitations are reported without private data or release claims. |
