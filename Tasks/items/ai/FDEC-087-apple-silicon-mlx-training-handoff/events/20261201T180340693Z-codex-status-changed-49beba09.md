---
schema: fdtasks-event/v3
event_id: 49beba09-f34a-4764-a155-cb2eb6ce57ca
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-01T18:03:40.708Z
actor: codex
base_revision: "300bbe5d21db375bf7260186ce7a87457801ddb6"
server_revision: null
---

InProgress -> Blocked. Native Windows authenticated the original handoff,
owner transition, return receipt and payloads, original producer source,
checkpoint receipt and producer v2 evaluation receipt. Cross-host evaluation
now retains the exact producer's reviewed prompt contract. Evidence:
`evidence/native-windows-handoff-auth-v1.md`, SHA-256
`86e70c77d5b9055614acb4d0e085e35c3e903cfca0270e7560e81f2cefdba95d`.
The focused synthetic tests and exact producer prompt tests passed. No actual
corpus inference, model export or completed return is implied.

The owner confirmed no newer signed authority and matching reviews exist for
the original 277-record inventory. Revision 10 has a different inventory and
omits 54 historical test identities, so neither the archived revision-2 ledger
nor the historical reviews can be silently treated as current. Continue only
after a genuinely current authority and independently reviewed anchors for the
exact historical inputs are provided, or a separately qualified path preserves
the same consent and provenance requirements. The protected original artifacts,
native staging and failed read-only copies remain recoverable. The task, D003
gate, FDFiles integration and stable release remain open.
