---
schema: fdtasks-event/v3
task_id: FDEC-343
created_at: 2026-12-21T21:28:37Z
actor: codex
owner: codex
base_revision: 7238e151ea02d202c99c3e521fee09f41840de9a
server_revision: null
task_sha256: d1746661731356f815ceff1447942d061baf6f285c7c32193adc3f9a5a954e7c
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
event_id: 2d2abe30-ca25-4d30-a12b-823edc27cfd0
event_type: scope-amended
---

The owner selected GitHub-hosted Ubuntu 24.04 following FDUpdate, and
removed the dedicated self-hosted runner requirement. Qualify an ephemeral
GitHub-hosted x64 job with independently approved digest-pinned HTTPS input
and the existing exact detached signature and artifact checks. Retain the
manual main workflow identity and main-only fdupdate-release environment
and environment-only publishing credential. Keep the candidate in the
dormant documentation path pending exact independent activation review,
administrator binding readback, compatible production operands and release
approval. This claim has no live side effects beyond publishing task records.
