---
schema: fdtasks-event/v3
event_id: ca45c231-bdd8-48e4-b8d6-200972033101
task_id: FDEC-346
event_type: status-changed
created_at: 2026-12-22T16:56:55Z
actor: codex
owner: codex
base_revision: ab74b13df982933557fe74262fb234a13905171f
server_revision: null
task_sha256: 016d6812a16c5aadd4645aff2599472f4c42accc8464198d05e49b761dc84d36
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/model-publication-resume-readiness-v1.json
readiness_sha256: d84d9743e04ae387fd6bc6aa8152b4e5ba3298322a846b448c2fd4442ec579f4
verification_file: evidence/model-publication-replay-blocked-v1.md
verification_sha256: 81afafa54685ded78b5f9ee294e1cad93e479c3e25ebea57c6d15cb5135558a7
---

InProgress -> Blocked. Exact FDUpdate model retry attempt 3 returned HTTP 409 with no public receipt. The replay allowance is exhausted. Resume only on exact operator reconciliation and authorized recovery.
