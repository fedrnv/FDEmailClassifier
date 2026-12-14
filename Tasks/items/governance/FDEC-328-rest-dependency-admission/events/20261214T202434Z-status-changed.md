---
schema: fdtasks-event/v3
event_id: e6339ca2-db3f-4e87-b19b-27d38aa5105b
task_id: FDEC-328
event_type: status-changed
created_at: 2026-12-14T20:24:34Z
actor: codex
owner: codex
base_revision: "ad0c477fda9ca6a7f83265130771fffad35b1a01"
server_revision: null
task_sha256: "46b8a8abf2f4a68e05bb12267cc6caef12a83b636776193eda2d0b72acf75dd1"
policy_sha256: "195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a"
repository_rules_sha256: "d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8"
evidence_file: evidence/verification-cleanup-blocker-v1.md
evidence_sha256: "b53cdb9b30fb78c00a1f636cc267388e1ed9f28983aca085a2fad07430279138"
---

InProgress -> Blocked.

The dependency baseline passed scoped verification and is already published.
The automatic command policy rejected disposal of the exact owned scratch.
Preserve the denial and leave verified closure and first version request pending.
Independent FDEC-036 candidate revalidation can use the published baseline.
