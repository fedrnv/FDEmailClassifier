---
schema: fdtasks-event/v3
event_id: 74c43fb4-3284-4b71-b0cb-d89a051c39be
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-01T20:31:21.450Z
actor: codex
base_revision: "a15ba75691a472df99a0cd2d7b7bdbe01610d5e5"
server_revision: null
---

Blocked -> Blocked. The selected providers share the same 150 historical test
identities, all absent from current revision 10; their validation identities
are identical and FDEC-215 training is a subset of FDEC-223 training. The
supplied revision-9 training-review anchor binds revision 9, not revision 10.
Details and limits are in
`evidence/selected-provider-current-review-boundary-v1.md`, SHA-256 `4deb22f7f22a274789c24b1ba3c2a1cc5c6ff4869341f7208bfe9976898f25c9`.

The owner was asked whether later original signed consent and matching review
anchors exist for this distinct selected-fit test set. Revalidate any supplied
records and preserve the separate revision-2 handoff blocker. The selected
provider handoff receipt keys remain unmatched. No input replay, new inference,
publication, FDFiles activation or task closure is implied.
