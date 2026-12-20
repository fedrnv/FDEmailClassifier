---
schema: fdtasks-event/v3
event_id: dfd6157c-95b1-4cf8-858f-b8c8376a1167
task_id: FDEC-053
event_type: status-changed
created_at: 2026-12-20T18:19:25Z
actor: codex
owner: codex
base_revision: "93dbbe9d360fa11cb92713390ecc991c2fd5d85b"
server_revision: null
task_sha256: 772c8b4e0a4a5cb6987a2b8112e9b800e7856a1f8ff85f046452d35edd351e61
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
evidence_file: evidence/linux-sdk-audit-context-v1.md
evidence_sha256: 46735022239fd8b1c919929e9a81806e3196e146e2475e1f193b24bba6adf9ea
---

InProgress -> Blocked. The exact published Linux SDK source recipe adds four
audit records with the original functional inputs unchanged. Deterministic
assembly, historical replay and issuance-disabled archive and synthetic signed
preflight passed. Artifact-specific production review, D008 review, signed
production identity, release acceptance and explicit operator authority are
pending. FDUpdate provisioning remains a separate administrator action.
