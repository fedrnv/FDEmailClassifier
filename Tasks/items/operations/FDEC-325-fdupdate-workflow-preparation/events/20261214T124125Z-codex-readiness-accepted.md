---
schema: fdtasks-event/v3
task_id: FDEC-325
event_id: e5da3066-6ee9-487d-947a-d66a3398fb2a
event_type: readiness-accepted
created_at: 2026-12-14T12:41:25Z
actor: codex
owner: codex
base_revision: "b63282cd0126eacad69604a6e6a963925fff7354"
server_revision: null
task_sha256: "9bceac361c817b765deca5c855854eccea3a736f50ed42ec98a5d4d36a73fdb6"
policy_sha256: "195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a"
repository_rules_sha256: "d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8"
readiness_file: evidence/readiness-v2.json
readiness_sha256: "10b40b5eafb5eb958b2446591d0568b2670f399ca2cbf0718066fe350d7c11ad"
---

Revalidate the owned FDEC-325 claim after verified FDEC-326 recovery. The canonical SHA-256 of readiness-v1.json is 66829cbcadb53acf84c8bff67061f2932eccbec54e1ccad683e786f6c0231bbf. The original claim prose recorded a Windows worktree digest prior to Git line-ending normalization. Preserve its bytes and bind the current brief to the canonical evidence and refreshed accepted source.
