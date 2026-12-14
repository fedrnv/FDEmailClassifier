---
schema: fdtasks-event/v3
task_id: FDEC-324
created_at: 2026-12-14T16:59:31Z
actor: codex
owner: codex
base_revision: "98db2785bcdcdabe1888bf6f7d1b0a5169b58ef2"
server_revision: null
event_id: 5c777f7b-795d-47cb-b2eb-6cfd4d46c598
event_type: status-changed
task_sha256: 56c2e231391fc27ae66431bb95b5314bb3184daf2147233f881cab35b857afbd
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
closure_proof: evidence/closure-proof-v1.json
closure_proof_sha256: 432b324b5c3ef3eb7f6e2b21bf0511c2011df504a3f3b3504ecb4dcb3d0443a6
---

InProgress -> Done.

Two full local pinned stock CPU builds produced the same verified 534023348-byte
archive. Safe unpack reproduced the exact standard Q5_K_M GGUF and its
checksums. The separate pinned Linux CPU runtime passed the technical load
diagnostic.
