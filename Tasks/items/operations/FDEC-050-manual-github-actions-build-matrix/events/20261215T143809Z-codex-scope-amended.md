---
schema: fdtasks-event/v3
task_id: FDEC-050
created_at: 2026-12-15T14:38:09Z
actor: codex
base_revision: b2b05b1772c9510d1cdad78034448292b9e3b4bf
server_revision: null
task_sha256: 59b2cea0f0755797f656726ef11dd8ce6586501266d63853ec147b130b7d2822
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/readiness-v1.json
readiness_sha256: de9cdf01ff35f7b06b7b6eb85eb256d0415dcf38e672f3a518112eb0659d418f
event_id: ed3f009b-be94-48ec-ac8e-6f4da23c1121
event_type: scope-amended
---

Add only the hosted command-graph admission call in scripts/validate_tasks/repository.ps1. Its existing FDEC-050 embargo explicitly requires this integration. The workflow, its validator and local tests remain under the approved build paths. Existing native qualification and historical replay rules remain binding.
