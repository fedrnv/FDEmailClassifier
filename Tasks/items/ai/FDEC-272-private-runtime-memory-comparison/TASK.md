---
schema: fdtasks-spec/v3
id: FDEC-272
title: "Measure private selected runtime startup across model formats and profiles"
type: Task
area: ai
component: selected-model-resource-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-271]
created_at: 2026-12-05T17:30:04.438Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure isolated CPU startup resources for the original, Q8 and Q4 selected model sets across one-to-three-role profiles."]
  packets: ["Bind private model identities to synthetic test observations and measure the unmodified selected runtime under bounded isolated CPU resources."]
  independent_acceptance: false
  boundary_reason: "The runtime measurements are meaningful only with their exact input identities, isolation and measurement limitations."
---

# FDEC-272 - Private selected runtime startup comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and
excludes pruning. Existing FDEC-267 component probes do not measure the
selected runtime, simultaneous model combinations or protected snapshots.
Measure startup of the three exact original GGUFs and their six exact private
Q8_0 and Q4_K_M variants using the current unmodified CPU runtime and opt-in
shared Linux snapshots. Include all seven nonempty role subsets for each
format, one process at a time. Use synthetic metadata, small synthetic heads
and a clearly test-only independently generated signing key; these signatures
must not be represented as real rights, project admission or a release grant.

Verify original and candidate identities against FDEC-267 protected evidence
before and after; retain originals, do not change production identity guards
or expose model hashes or weights in Git. Synthetic manifests only authorize
this isolated test setup. Do not execute inference for unqualified hashes,
process actual email, publish models, deploy, prune or integrate FDFiles. A
bounded unsuccessful or resource-exhausted case is reported without retrying
unchanged or hiding it. Measure startup phase timings, process peak RSS and
cgroup memory peak where possible; distinguish candidate snapshot preparation,
model startup and cache conditions. These measurements do not establish
classification quality, security-head equivalence, real-mail authority,
steady-state service capacity or cold-cache latency.

Run only on the owner-authorized VPS, CPU only, one case at a time, private
network, no swap, bounded memory and CPU with sufficient host headroom. Keep
private artifacts root-protected and record compact aggregate evidence; never
publish weights, secrets, email bodies or raw model output. Allowed paths:
this task's scripts, append-only evidence and events and its first closure
version request. Use the existing pinned project and CPU engine source without
modifying production code.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Identity, isolation and synthetic test observations | Verify protected FDEC-267 aggregate and original/derivative hashes, test-only issuer, resource and network limits, pinned engine and normal non-synthetic runtime build | Exact private inputs are traceable and unchanged; no production authority or guard is manufactured. |
| AC-02 | Three formats and seven role profiles | Run sequential isolated CPU startup cases with the same shared-snapshot settings and bounded resources; record success or exact failure and peak/timing measurements | A comparable 3-by-7 matrix of observed outcomes with process and cgroup metrics where available. |
| AC-03 | Interpretation and preservation | Independently recompute published aggregates from protected result records, rehash input files and inspect outputs | Metrics and limitations are correctly described, originals remain intact, and no claims of quality or model admission are made. |
