---
schema: fdtasks-event/v3
event_id: 566a3aaa-ac5f-4df1-9b87-50cc55810631
task_id: FDEC-346
event_type: status-changed
created_at: 2026-12-22T15:45:00Z
actor: codex
owner: codex
base_revision: fef72e6d900ee66de25f9b8c06784dee7b899b56
server_revision: null
task_sha256: 016d6812a16c5aadd4645aff2599472f4c42accc8464198d05e49b761dc84d36
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/model-activation-readiness-v1.json
readiness_sha256: f05d89eb12133ccc5089f052225f8c6786ee988d34a656688dd58231d291eb9f
verification_file: evidence/model-publication-blocked-v1.md
verification_sha256: 809da74056fa64a4ca8d02cbeeaf611779ddd18a3d7ce6e432da656e4fa36d6c
---

InProgress -> Blocked. The exact model passed signing and hosted staging, but FDUpdate returned HTTP 503 twice for the same publication request. Resume on authorized exact publisher journal, storage and retention reconciliation. No public model receipt was observed.
