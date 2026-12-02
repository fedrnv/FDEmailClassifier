---
schema: fdtasks-event/v3
event_id: f7017ecb-dd0e-4ad9-87c9-1195fe164927
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-02T22:08:13.521Z
actor: codex
owner: codex
base_revision: "127f4acbb7f024c1ebd782c3bc613b06c133d358"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> InProgress. Resume the same owner's registry work under the approved
D003/D004 software exception. Add producer-compatible manifest HMAC verification
for the selected package, with a caller-supplied 32-byte key and bounded,
unambiguous canonical input; use independently produced synthetic fixtures.
AC-01: a valid producer-format signature binds the same selected identities;
AC-02: tampered bytes, bad keys, ambiguous JSON and unsupported canonical forms
fail without changing selection. Direct dependency and lockfile edits are included
only as needed for a maintained HMAC implementation. Signature verification
does not grant use rights or issue an inference token. No project keys, trained
weight execution, real mail, CUDA, activation or release is included.
