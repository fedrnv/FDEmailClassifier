---
schema: fdtasks-spec/v3
id: FDEC-277
title: "Measure profiled candidate memory with private model weights"
type: Task
area: ai
component: profile-memory-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-272, FDEC-276]
created_at: 2026-12-05T20:32:46.330Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure selected-snapshot startup memory against full retention using the same private model files and runtime."]
  packets: ["Compare isolated full and profiled candidate startup across formats and role subsets with verified identities and bounded resources."]
  independent_acceptance: false
  boundary_reason: "The comparison requires matched measurements, exact input identities and isolation to be interpretable."
---

# FDEC-277 - Profiled candidate memory comparison

## Goal and scope

Measure the FDEC-276 runtime with complete-retention control and selected-retention
candidate against the exact FDEC-272 private F16, Q8 and Q4 model files. Test all
seven nonempty role subsets in each format, one isolated process per control and
treatment, with matching runtime roles. Use normal CPU production-code build,
synthetic test metadata and test-only signing identity; no inference, actual mail,
model admission, production guard changes, pruning, redistribution, deployment,
CUDA or FDFiles integration. Check identities and protective limits before and
after. Keep model contents and detailed private records on the authorized VPS.

Each unit uses private networking, no sockets or swap, bounded memory and CPU;
a failed case is reported without unchanged retry. Report candidate snapshot
bytes, process and cgroup peaks and startup timing, with warm-cache and single-run
limitations. No accuracy, quality or complete-service sizing claims are implied.
Allowed paths: this task's scripts, evidence and events and its first closure
version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Input identity and isolation | Verify protected source hashes, synthetic authority, normal runtime build and resource boundaries; technical preflight | Exact model identities remain private and unchanged, no admission or real mail is involved. |
| AC-02 | Matched retention comparisons | Run each role subset and format once per retention mode in isolated sequential CPU units | A complete comparable matrix with candidate budgets, process and cgroup peaks, timing and explicit failures. |
| AC-03 | Aggregation and limitations | Independently recompute from protected observations, reverify model identities and inspect evidence | Correct aggregate, preserved original files and no unsupported quality or service sizing claims. |
