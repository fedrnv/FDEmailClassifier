---
schema: fdtasks-event/v3
event_id: bf15b340-5b01-403c-9f2e-ea9819dfb9e6
task_id: FDEC-053
event_type: status-changed
created_at: 2026-12-20T17:45:25Z
actor: codex
owner: codex
base_revision: "c5d1bc88cb125f387cc7d0c4dc742abcfd23878c"
server_revision: null
task_sha256: 772c8b4e0a4a5cb6987a2b8112e9b800e7856a1f8ff85f046452d35edd351e61
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
evidence_file: evidence/linux-sdk-native-candidate-v1.md
evidence_sha256: a2cf8d002793fd938252c1a0470578148082300211522e7bb21807f7cc01169c
---

InProgress -> Blocked. The exact retained Linux SDK source archive passed
native Rust 1.98.0 build and linkage, a standalone model-free SDK smoke with
the portable llama.cpp CPU feature, and a native shared-library ABI smoke.
The accepted production version, exact signed and cleared assets, D008 review
and separate applicable release and FDUpdate authority remain pending.
