---
schema: fdtasks-event/v3
event_id: 0acf64fa-f7b5-4f3b-a050-7c205babe610
task_id: FDEC-087
event_type: status-changed
created_at: 2026-11-30T22:13:41.267Z
actor: codex
base_revision: "c89cbb9a52c3d61de9dcfa60ec81a75e39b7b801"
server_revision: null
---

InProgress -> Blocked. The owner-bound CPU receiver and its local synthetic
tests were published at the base revision. Its original-workstation progress
evidence is `evidence/windows-cpu-receiver-progress-v1.md`, SHA-256
`bdf7c4355223156e20eb9de20e50a9d240f751a0bad872a29eb7d90a3824840a`.
The actual isolated receiver reached input admission and rejected the formal
return without creating an export. The owner's supplied signed authority is
revision 3, while the formal return records revision 2 and separately
authenticated later materials include revisions 9 and 10. The relationship
between these histories and the latest review anchors is not established.

Restart predicate: receive the current signed consent ledger and available
complete revision history, plus the corresponding current training and baseline
review anchors, from the owner-selected protected source; authenticate and reconcile
them without altering signed history or bypassing the producer's admission checks.
Revalidate current ownership, source and readiness before the next execution.
If the current authority cannot safely admit the historical return, retain the
rejection and resolve the documented discrepancy instead of inventing consent.

The original producer, privately held artifacts, exact input snapshots, CPU runtime
and owner confirmation remain in protected workstation storage. The evaluated
two-provider package is distinct from the formal return; neither a public model
release nor FDFiles activation follows from the CPU portability tests. Continue
dependency-ready independent work under the one-task-per-turn and active-Epic
rules while the missing authority is supplied.
