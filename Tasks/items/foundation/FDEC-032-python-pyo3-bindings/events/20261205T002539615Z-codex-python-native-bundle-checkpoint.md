---
schema: fdtasks-event/v3
event_id: 7c9d9aff-af69-4861-b783-679d443f85cd
task_id: FDEC-032
event_type: status-changed
created_at: 2026-12-05T00:25:39.615Z
actor: codex
owner: codex
base_revision: "ec2df9558db5725519ce929adbec5d2189974ad1"
server_revision: null
task_sha256: "b0761c52cfed383940ed88f0ea1866b66d967e077a242439b31da6e394f68cce"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Published preliminary Python native-bundle binding in
ec2df9558db5725519ce929adbec5d2189974ad1. Evidence: evidence/python-native-bundle-v1.md, SHA-256 cad7af448acb3c05aabe87d4f6a23a2a3428deaa1b0cb96c277d5645577342ed.
Windows normal-wheel and Linux focused synthetic tests passed; the Windows
synthetic-feature suite passed after an incorrect environment setting and is
recorded as FLAKY. The normal wheel was restored. The object remains preliminary
and cannot create an admitted classifier. D003, D004, model rights, current
trust, actual inference, FDEC-032 closure and release remain open.

In a new task-scoped turn refresh both repositories and pursue the next direct
production integration step: inspect admission construction and disabled-by-
default FDFiles host wiring, select an authorized ready task, and publish its
claim before implementation. Keep the current trust, model-rights, mailbox and
publication boundaries; do not infer admission from the preliminary bundle.
No real mail, trained weights, CUDA, live activation or release was used.
Preserve audit fixtures and previously denied cleanup targets.
