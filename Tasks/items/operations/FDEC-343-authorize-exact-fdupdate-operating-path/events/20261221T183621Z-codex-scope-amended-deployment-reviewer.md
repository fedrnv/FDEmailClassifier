---
schema: fdtasks-event/v3
event_id: 49b83c51-12c2-4478-ae14-dac168212a0d
task_id: FDEC-343
event_type: scope-amended
created_at: 2026-12-21T18:36:21Z
actor: codex
base_revision: 9a620c99980e14f62b3e0bc26f2c192312f8f00b
server_revision: null
task_sha256: d1746661731356f815ceff1447942d061baf6f285c7c32193adc3f9a5a954e7c
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
---

The owner removed the GitHub deployment reviewer and prevention-of-self-review
requirements from the FDEC-343 operating path. For AC-01, require the main-only
`fdupdate-release` environment and `FDUPDATE_PUBLISHING_SECRET` scoped exclusively
to that environment. Keep explicit manual dispatch from `refs/heads/main`,
signed-artifact verification, independent activation review, exact-bound
FDUpdate administrator confirmation and isolated runner qualification.

The GitHub readback identified environment `31625923372`, the single branch-type
deployment policy for `main`, no required deployment reviewer and project key
`fdemailclassifier`. The required environment credential and a qualified runner
are still pending. Installation and release dispatch remain separately gated.
