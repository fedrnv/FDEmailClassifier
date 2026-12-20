---
schema: fdtasks-event/v3
event_id: 818c87f4-399a-47a4-a9c7-d5298cb5c45b
task_id: FDEC-053
event_type: scope-amended
created_at: 2026-12-20T19:08:16Z
actor: codex
owner: codex
base_revision: "01549fe6caf2b02699b98393fe115b6e730bec4b"
server_revision: null
task_sha256: 772c8b4e0a4a5cb6987a2b8112e9b800e7856a1f8ff85f046452d35edd351e61
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/linux-sdk-verifier-scratch-readiness-v1.json
readiness_sha256: bc108c25878184497acdb44ff8a2fbcf61680cf7f83861d63eeea27de0cbe381
---

Admit scripts/security/verify-rust-sdk.sh and docs/release/rust-sdk-checksum.md for project-local scratch and operator guidance, plus one anchored /local/ rule in .gitignore so fresh checkouts ignore the default scratch.
