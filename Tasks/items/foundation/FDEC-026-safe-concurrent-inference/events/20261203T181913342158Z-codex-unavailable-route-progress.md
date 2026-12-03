---
schema: fdtasks-event/v3
event_id: 75cc0610-7914-4a71-b2ed-39e1a69f8e73
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-03T18:19:13.342Z
actor: codex
owner: codex
base_revision: "405ef3b5421525855ea77c5b0748422ec61c6029"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. The conservative 1.0 selected-route failure policy is
recorded and verified for both providers without the unavailable original
routing source. Evidence: `evidence/unavailable-route-policy-v1.md`, SHA-256
`d1e7105b26def2be65149100687e5a6ed9765036e5531b75217085b5d39bb04e`. Both providers must yield valid classified results; incomplete routes
return an error without a category, and subsequent requests continue. This is
not a claim of equivalence to the historical fallback or of actual model quality.

Formal FDEC-026 closure remains gated by actual-model qualification and D003;
no real mail, trained weights, Mac, CUDA or release was used. In a fresh
task-scoped turn refresh both projects and continue toward a model-admission and
FDFiles integration path that does not require the unavailable historical
routing program, without inventing consent or weakening actual rights checks.
Previously policy-rejected cleanup targets remain untouched.
