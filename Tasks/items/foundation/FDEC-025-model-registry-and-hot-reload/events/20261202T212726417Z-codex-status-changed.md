---
schema: fdtasks-event/v3
event_id: 7fa7233a-bb86-41e8-95f0-7f99cd46b6e5
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-02T21:27:26.417Z
actor: codex
owner: codex
base_revision: "350f1d52adfcfcfb53e793ff6ee1e5696684b526"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> InProgress. Resume the same owner's registry work under the
approved D003/D004 software exception. Assess and, if supported, implement a
bounded Windows native snapshot handoff with immutable lifetime, safe cleanup
and no public model-admission token. AC-01: an owned synthetic snapshot remains
readable by the native consumer while mutation and path replacement are denied;
AC-02: cleanup, failed startup, unsupported environments and adversarial file
handles cannot corrupt other files or publish an unsafe handoff. Preserve
private data, disk and existing workspaces. No trained-model execution, real
mail, CUDA, FDFiles activation or release is included.
