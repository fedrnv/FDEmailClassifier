---
schema: fdtasks-event/v3
event_id: dfe63abe-18d2-4581-b86c-2b99b21b3b06
task_id: FDEC-052
event_type: scope-amended
created_at: 2026-12-20T16:05:07Z
actor: codex
owner: codex
base_revision: 134eb450711814ae56fd5b7702b1c610022953c2
server_revision: null
task_sha256: 43b53ba23689c5edbf2ea1b3c221c55667609e434da151b581ce045923fd96bc
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/dormant-graph-readiness-v1.json
readiness_sha256: 78adbd1d946f7a7a7927868167e5ae83235941446e87ad7830c9d12ba3ce18c6
---

Admit only the exact dormant publication graph in scripts/build/workflow-policy.ps1 and update its direct offline fixture under docs/release/rollback. Isolate the Python invocation in the existing offline template so the staged asset is outside the import path. Update the directly affected FDUpdate documentation and focused staging checks. The production workflow path remains absent.
