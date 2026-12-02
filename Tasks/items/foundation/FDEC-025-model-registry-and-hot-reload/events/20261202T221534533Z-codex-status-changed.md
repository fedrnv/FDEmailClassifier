---
schema: fdtasks-event/v3
event_id: 065b6a90-e84e-4d40-9a24-66b24e1bf728
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-02T22:15:34.533Z
actor: codex
owner: codex
base_revision: "56a872e5a9b817ee8b148b358bca8787971afbb8"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. The selected registry can authenticate producer-format
HMACs with a caller-provided key before binding component identities. Independent
synthetic vectors and rejection checks passed; the original manifest's canonical
form was checked and an unrelated test key was rejected. Evidence:
`evidence/selected-manifest-hmac-v1.md`, SHA-256
`b4aabdf0582373d618acf8d1df27c20b010cd54ecb871450f6e23fb4b23200a8`.
No project key, actual-model inference or real mail was used. Current rights,
actual-model qualification, D003/D004 closure and release remain open.

In a new task-scoped turn refresh FDEC-087 and assess whether the already
owner-authorized private consent authority can safely verify the original
evaluated manifest through the new implementation without exposing a key or
executing weights. A matching signature is evidence only and does not resolve
the distinct current-review and held-out consent boundary. Preserve the private
workspace, actual key permissions and existing receipt evidence.
