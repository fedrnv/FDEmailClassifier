---
schema: fdtasks-event/v3
event_id: a6fb84f5-2641-4371-a936-36f7a3c55a56
task_id: FDEC-290
event_type: scope-amended
created_at: 2026-12-06T05:18:38.685Z
actor: codex
owner: codex
base_revision: "fafbf52b0f0fc18b6836d8b3d167c0a97231a224"
server_revision: null
---

Include `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs`
in the task's allowed paths solely to update the existing direct compatibility
test for explicitly opted-in shared guard tuples. The test must retain default
denial and exercise the exact private tuple path without admitting production
models, mail or changing the task outcome. Refresh readiness before that edit.
