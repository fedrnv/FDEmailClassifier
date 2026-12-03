---
schema: fdtasks-event/v3
event_id: 24845faf-0339-4908-b507-f288ac8db8c0
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-03T21:55:33.872Z
actor: codex
owner: codex
base_revision: "77e76b7a92a7fe2e9742e108efaef837baa83791"
server_revision: null
task_sha256: "ef5a8045cde6b16fb179b748b2138bbdb6c13649e5dc059ba406ffe01ffe1b06"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> Blocked. New owner-supplied evidence matches the hashes in all four
selected-provider historical review envelopes; the original routing study is
also recovered with its expected identity. Details and limits are in
`evidence/selected-review-evidence-recovered-v1.md`, SHA-256
`4834c442614029e8342f17680c5da984ffa547fc0dc3a5042b10b887c68af388`.
The documents support historical provenance but do not themselves authorize
training or current model use. The owner reports successful separate handoff
HMAC checks on Mac; the encrypted key container remains unopened here pending
secure transfer of its separate password.

In a new task-scoped turn assess the recovered validation fallback against the
owner-approved D004 software scope and its runtime failure boundaries; preserve
the existing conservative behavior until an implementation and focused checks
justify changing it. Current consent, review anchors, FDFiles use rights and
trusted model admission remain separate. No real mail, trained-model inference,
CUDA, model publication, FDFiles activation or task closure is implied.
