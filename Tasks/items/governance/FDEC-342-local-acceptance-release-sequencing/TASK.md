---
schema: fdtasks-spec/v3
id: FDEC-342
title: "Sequence local distribution acceptance before operational release"
type: Correction
area: governance
component: task-lifecycle
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-20T19:30:39Z
created_by: codex
atomicity:
  outcomes: ["An append-only D008 acceptance and operational release graph preserves every release requirement without circular review authority."]
  packets: ["Publish the coupled scope decision and release-stage prerequisites as one dependency-safe task-record change."]
  independent_acceptance: false
  boundary_reason: "Local criteria and successor release obligations need one coherent cutover to preserve mandatory work and downstream prerequisites."
---

# FDEC-342 - Sequence local distribution acceptance before operational release

The owner selected the split between local acceptance and operational issuance. Planning source is b4f8bb506a22882c5de7228eae9ab7008b8c8961. FDEC-056 depends on FDEC-052 and FDEC-053, and the published FDEC-052 and FDEC-053 checkpoints require the D008 review before live effects. Requiring those effects to close the two D008 tasks makes the review prerequisite circular. This is a task-level acceptance topology correction under FDTasks 5.13 and the unchanged adopted repository rules.

Allowed paths are this item's records and first version request, one S001 membership event, append-only D008 scope and FDEC-052/FDEC-053 criterion/scope events and evidence, the next development Epic and its local release-path task records, and necessary additive downstream dependency records. Preserve all accepted bytes and claims. Do not start release, change product or workflows, touch credentials or adjacent repositories, issue release versions, or close D008 or its members. D008 remains the active Epic and local gate/review dependencies remain mandatory.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Local D008 scope and exact candidate review precede operational effects. | Project accepted graph with scripts/validate_tasks/repository.ps1 and inspect the hash-bound effective criteria with Get-EffectiveCriteria. | Clean full-history LF Windows worktree. FDEC-052 and FDEC-053 require complete local evidence, with original safety checks and membership preserved ahead of FDEC-056 and FDEC-057. |
| AC-02 | Track actual code/SDK and separately admitted model release with protected downstream prerequisites. | Inspect projected graph, authorization prerequisites and gate/review paths against the accepted records and relevant downstream dependency projection. | No circular authority, no early live effect, no lost destination requirement, and D009 and FDEC-239 preserve the relevant real-release prerequisite. |
| AC-03 | Publish and verify the bounded correction. | Check append-only Git diff, official task validator, exact remote readback and independent objective review. | All previous bytes and statuses are preserved. Record the verification and first closure request before cleanup of the owned checkout. |
