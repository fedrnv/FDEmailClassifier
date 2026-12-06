---
schema: fdtasks-spec/v3
id: FDEC-296
title: "Avoid repeated dependency-cycle traversal"
type: Correction
area: governance
component: task-validator
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-06T11:41:40.460Z
created_by: codex
atomicity:
  outcomes: ["Preserve dependency-cycle rejection while avoiding repeated traversal of already validated subgraphs."]
  packets: ["Update the shared repository graph check and verify direct and production-entrypoint behavior against valid and invalid dependency graphs."]
  independent_acceptance: false
  boundary_reason: "The faster traversal and preservation of its cycle and admission boundaries form one validator contract."
---

# FDEC-296 - Avoid repeated dependency-cycle traversal

## Goal and scope

Repeated repository projection and native admission checks consumed tens of
minutes while progressing the owner's model-optimization work. At published
base `079dc78`, `scripts/validate_tasks/repository.ps1` revisits every shared
dependency path independently in `Visit`; a read-only count of initial specs
estimated 842,099 recursive visits for 175 records, before considering
accepted relationship events. Other work, including Git calls, may contribute
to elapsed time. FDEC-295's closure event is the durable checkpoint: D003 is
active, FDEC-295 is Done and the next objective is continued model optimization
before FDFiles integration, without pruning or CUDA.

Change only the shared dependency-cycle traversal so a subgraph is reused only
after all its descendants have successfully passed for the current projection.
Preserve the existing case-insensitive ID semantics, graph order, missing-node
validation, cycle rejection, error behavior, accepted dependency amendments,
records and output contract. No cache may survive or be shared across separate
invocations or changed graphs. Do not waive admission, change ownership,
readiness, status, scope, privacy, security, release gates, accepted records,
FDTasks normative rules or their versions. Native admission remains qualified
at its actual 5.6 compatibility boundary; developer policy remains 5.7.

Keep the traversal and its tests local, with no hosted acceptance tests. Check
acyclic diamonds and shared subgraphs, self and disconnected cycles, cycles
following shared edges, repeated dependencies, fresh invocation after graph
mutation and no accidental pipeline output. Test the actual repository and
native dependency-amendment entry points, not only an isolated imitation.
Record before/after behavior and a deterministic work-count or equivalent
measurement; wall-clock observations alone are not correctness evidence.
Use only owned disposable fixtures and verify cleanup boundaries. After this
Correction closes or reaches a bounded stop, immediately revalidate D003 and
resume the exact model-optimization objective from the FDEC-295 checkpoint.

Allowed implementation paths: `scripts/validate_tasks/`, this task's scripts,
evidence and events, and its first closure version request. Preserve unrelated
files and accepted history. No model or dataset use, deployment or integration.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Shared acyclic dependency subgraphs | Direct tests of the production graph checker on synthetic diamonds and repeated edges, including deterministic work count | Each fully checked node is reused within one invocation; no extra pipeline output or changed accepted result. |
| AC-02 | Invalid or changed dependency graphs | Direct negative cases for self, disconnected and shared-edge cycles and repeated invocation after mutation; production missing-node and amendment checks | Every invalid graph remains rejected, with no stale cache reused across calls. |
| AC-03 | Current repository and native entry points | Local repository projection and directly affected dependency-amendment/admission tests on owned fixtures | Accepted projection and existing negative admission behavior remain intact; elapsed baseline and candidate are reported with limits. |
