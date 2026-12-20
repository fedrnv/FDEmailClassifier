---
schema: fdtasks-event/v3
event_id: 36b1e330-cd63-486d-8856-9249d44b6de4
task_id: FDEC-053
event_type: status-changed
created_at: 2026-12-20T16:44:15Z
actor: codex
owner: codex
base_revision: "7ba446f9413e59d9560e8093b244c29957d00eab"
server_revision: null
task_sha256: 772c8b4e0a4a5cb6987a2b8112e9b800e7856a1f8ff85f046452d35edd351e61
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
evidence_file: evidence/linux-sdk-local-candidate-v1.md
evidence_sha256: 0802765d995b4f2e15391a65c2e050d8f716f89a88b47ef3b5d2450abb07cc69
---

InProgress -> Blocked. The exact current Linux x86_64 Rust SDK source archive
passed local reproducibility, package integrity, Windows-host Linux-target
workspace checking and offline archive-only dry run. The accepted production
version, exact signed and cleared assets, D008 review and separate applicable
release authorization remain pending. See the bound evidence for the retained
artifact and the cleanup boundary.
