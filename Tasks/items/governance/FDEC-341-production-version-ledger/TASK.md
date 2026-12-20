---
schema: fdtasks-spec/v3
id: FDEC-341
title: "Initialize the production FDTasks version ledger"
type: Correction
area: governance
component: version-publication
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-055]
created_at: 2026-12-20T15:41:20Z
created_by: codex
atomicity:
  outcomes: ["An owner-authorized production FDTasks ledger starts at 0.0.0.0 and records each verified first closure once."]
  packets: ["Publish the ledger genesis and replay accepted first closures through the existing local publisher, with matching operator documentation and evidence."]
  independent_acceptance: false
  boundary_reason: "The genesis establishes the authority and starting state for replay of the pending closures."
---

# FDEC-341 - Initialize the production FDTasks version ledger

At baseline 1d057bb72f9e10e50d4ed580b32034250c41d641, FDEC-055 is Done and the repository has 178 version requests with no production ledger. The owner approved sequence zero at 0.0.0.0 and processing verified first closures. The local publisher and task validator retain their published implementation and recovery contracts.

Allowed paths are this item's records, its S001 membership event and first version request, Tasks/version-events, Tasks/version.json, Tasks/VERSION_HISTORY.md and the production bootstrap status paragraph in docs/release/versioning/README.md. Use a clean full-history LF detached worktree and the approved HTTPS origin. Product and release metadata, release or major allocation, package or model publication, hosted workflows and registries are outside scope. Preserve accepted history. If production replay fails, reconcile exact main and retain genesis without hand allocation or weakening validation.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Owner-authorized sequence zero | Compare owner authority, Git first-parent introduction and sequence-zero projections using VersionLedger.ps1 formatting helpers. | Windows PowerShell 5.1 and Git. The only genesis additions are the adoption event and two matching projections for 0.0.0.0. |
| AC-02 | Replay verified first closures | Run scripts/version/Publish-Version.ps1 with the exact genesis and authorized origin. Compare remote event order, request digests, evidence and projections. Repeat for idempotence. | Detached full-history LF worktree. Match one event per first closure in first-parent order and no extraneous effects. |
| AC-03 | Operational handoff | Inspect the updated operator paragraph, obtain independent review, verify the first closure request and dispose of the owned checkout. | Confirm documented genesis evidence and versionings paths, verified closure allocation, and clean replay with no pending requests. |
