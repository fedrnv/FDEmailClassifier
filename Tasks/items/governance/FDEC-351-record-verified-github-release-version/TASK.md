---
schema: fdtasks-spec/v3
id: FDEC-351
title: "Record the verified GitHub SDK release in the version ledger"
type: Correction
area: governance
component: verified-version-publication
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-347]
created_at: 2026-12-22T15:49:33Z
created_by: codex
atomicity:
  outcomes: ["Allocate the exact independently verified GitHub SDK release once in the canonical development ledger."]
  packets: ["Admit, verify, replay and allocate the bounded GitHub release request through the existing local publisher."]
  independent_acceptance: false
  boundary_reason: "Request admission and allocation are the two consumers of one release identity and must agree."
---

# FDEC-351 - Record the verified GitHub SDK release in the version ledger

Implement the dedicated verified GitHub release request path required by the accepted FDTasks 5.13 version policy and the FDEC-347 verified closure. Admit only GitHub release 493009367 in fedrnv/FDEmailClassifier, tag v0.1.0.0, producer 93dbbe9d360fa11cb92713390ecc991c2fd5d85b and the exact five FDEC-347 assets. An initial anonymous GET readback must confirm published metadata, tag commit and each downloaded asset length and SHA-256. Bind that receipt and separate ledger authority to the existing first-parent FDEC-347 records. Replay historical evidence offline. Allocate the RELEASE step once through the existing local allocator after independent review accepts the exact inputs.

Preserve prior request and event bytes, including the FDEC-347 first task closure and its distinct ITEM increment. Preserve closure and Epic ordering, idempotent retry/replay and rollback on invalid current inputs. The VERSION_HISTORY and state are generated solely by the existing allocator. Scope is scripts/version, the directly applicable task validator and focused fixtures under scripts/validate_tasks, the operational versioning documentation and this correction's records, S001 membership, the separate release and correction requests, and associated generated ledger paths. GitHub package, tag and release mutation, other distribution channels, major transitions and native qualification are out of scope. Use a disposable checkout, clean owned temporary downloads/fixtures, and preserve acceptance evidence.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | The already published SDK release authorizes exactly one canonical RELEASE transition. | Verify anonymous GET metadata/tag and five downloaded assets, publish the exact request, verify local and published allocation and replay. | Windows PowerShell, Git, curl and an isolated local Git publication fixture. Evidence is intact, RELEASE increments to 0.1.0.0 with EPIC and ITEM reset, and replay creates no second event. |
| AC-02 | Missing or mismatched release evidence, duplicate identity and unauthorized transitions fail closed while historical closures replay. | Exercise focused negative receipt, tuple and request cases plus existing version publication and task validation. | Fixture rejection preserves accepted ledger state and historical first-parent order. Ordinary task, bug, correction and Epic closures retain their behavior. |
