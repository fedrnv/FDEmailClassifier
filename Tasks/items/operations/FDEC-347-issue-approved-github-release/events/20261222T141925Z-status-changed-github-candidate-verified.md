---
schema: fdtasks-event/v3
event_id: 6c73a515-ca37-4adf-b4f7-3588c4a26527
task_id: FDEC-347
event_type: status-changed
created_at: 2026-12-22T14:19:25Z
actor: codex
owner: codex
base_revision: 326a285bbd89ec54c5ba613de7f0d1d66efef647
server_revision: null
task_sha256: daffb1bb896642332cc05a63bb9cb1a160bb57b850c1cbd37c054473e12501c1
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/github-candidate-readiness-v1.json
readiness_sha256: c975d31449b7b1c79e728de96eb648a0a72c577dff78209a632a40de428fa262
evidence_file: evidence/github-candidate-verification-v1.md
evidence_sha256: 2fb045ba0abd28926958a8944a5b6e4cf526490d15aed178585f280794e0e5de
---

InProgress -> Blocked. The exact owner-authorized local GitHub candidate passed signed dry run, archive and notice checks, and native Linux ABI smoke. GitHub issuance requires the separate exact production approval, credential review and authorized tag and release path.
