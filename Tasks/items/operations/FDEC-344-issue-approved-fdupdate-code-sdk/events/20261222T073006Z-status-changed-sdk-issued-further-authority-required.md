---
schema: fdtasks-event/v3
event_id: 2b8cd6e2-8f1f-4c12-8533-a2f527a868c9
task_id: FDEC-344
event_type: status-changed
created_at: 2026-12-22T07:30:06Z
actor: codex
owner: codex
base_revision: 19da8ad5fa6180290ce3686fb2322f6a21eaf2ca
server_revision: null
task_sha256: 4c2c6cb18b5dde8165fb99f7b1ee1ddf12eb232b08808e090a515973337a4454
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/sdk-0.1.0-staging-cleanup-fix-v1.json
readiness_sha256: 1facc24e417cc93ecd885d4729e7add582d34d904c7e5cf1b183c2894630e302
evidence_file: evidence/sdk-0.1.0-public-issuance-v1.md
evidence_sha256: 4f15adcc34995317692359fc034b7c687f7cd0b60e2af50305dd9bb54b98b574
---

InProgress -> Blocked. FDUpdate registered the authorized SDK 0.1.0, and public manifest, download and notice readbacks matched. Further issuance requires separate authority, exact approved packages and revalidated readiness for CLI, server and any additional applicable SDK or library targets.
