---
schema: fdtasks-event/v3
event_id: 6705dc25-e743-4a92-b1ae-1123f71e8762
task_id: FDEC-020
event_type: scope-amended
created_at: 2026-12-13T21:32:44Z
actor: codex
owner: codex
base_revision: "b4dc2f8b0c12866d4bd598d9db24bcd5a20ccd5e"
server_revision: null
task_sha256: "f538139180a611bd23acb18a0015c3f7a04d354affd48aafe1541304de95e9ce"
policy_sha256: "195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a"
acceptance_file: evidence/development-gate-acceptance-v1.json
acceptance_sha256: 1c4b6d2be14e1f03952194563b7353fcca9399f75d9f27b013725f97deb0502f
---

The project owner approved D003 development acceptance on reproducible synthetic
inputs and separated actual trained-model use. This refinement identifies the
local synthetic gate and places its command in the immutable task's allowed
docs/verification scope. The original matrix names DEVELOPMENT.md, which is
outside the task's allowed paths. Retain all dependencies and the negative
criterion. Historical private runs, model authority, actual Apple execution,
performance, quality, activation and release are outside this gate's authority.
