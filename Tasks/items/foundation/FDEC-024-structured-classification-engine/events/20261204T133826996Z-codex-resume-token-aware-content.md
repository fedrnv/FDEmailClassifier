---
schema: fdtasks-event/v3
event_id: 0c29e966-f644-4b9b-b2df-25afe2bde9c2
task_id: FDEC-024
event_type: status-changed
created_at: 2026-12-04T13:38:26.996Z
actor: codex
owner: codex
base_revision: "13f7d1175349b67845ab7e42dc8e9e16b4a739a9"
server_revision: null
task_sha256: "86c04d4ef6020500dca0ee37c90a79c3877e12a93ce03195d03741bf6d842b75"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> InProgress. Resume the same published owner claim under the
owner-approved D004 software overlap. Prepare tokenizer-aware validation of
unchanged evaluated email input, retaining fail-closed behavior for unknown
tokenizers and unsafe boundaries. Native 5.6 resume admission passed with
`evidence/readiness-token-aware-resume-v1.json`, SHA-256
`35cdcc48190b21b741a36df229d6f349c98f4b28a9648414b3bcbeca9f4a3ef6`.
Only synthetic messages and the random-weight technical GGUF are in scope;
actual-model admission, trained inference, real mail, CUDA and release remain
separate gates.
