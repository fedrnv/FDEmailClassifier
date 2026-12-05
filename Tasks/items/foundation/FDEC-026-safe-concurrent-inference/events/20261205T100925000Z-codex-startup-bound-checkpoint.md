---
schema: fdtasks-event/v3
event_id: 3b32a2df-7262-42f3-a910-09e6d44a8fee
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-05T10:09:25.000Z
actor: codex
owner: codex
base_revision: "223ad65824be504f021a318fab7a4af1406b12b0"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Published the bounded 300-second startup option and
focused Rust verification in `223ad65824be504f021a318fab7a4af1406b12b0`.
Evidence `evidence/startup-bound-v1.md` SHA-256 is
`cd85409634736813672e9c2a907f56f2b9c4069b69ec99a1b6fefd42212632d1`.
The D004 task cannot close under the approved software-only overlap.

In a fresh task-scoped turn refresh both repositories and resume the published
FDEC-032 owner. Update its obsolete 61-second negative test, verify acceptance
through the ordinary Python/native API and preserve rejection above 300 seconds,
the 60-second default and startup timeout resource ownership. Rebuild and verify
the CPU extension before resuming the separate FDEC-265 private diagnostic.
FDFiles still needs an explicit bounded startup setting if it requires longer
than the default. Do not equate synthetic authority with actual admission, use
real mail or CUDA, or alter previously rejected cleanup targets.
