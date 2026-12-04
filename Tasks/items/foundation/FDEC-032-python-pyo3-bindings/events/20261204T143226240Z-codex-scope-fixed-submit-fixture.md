---
schema: fdtasks-event/v3
event_id: 6c58ebc9-7455-43c5-a309-619245d5df41
task_id: FDEC-032
event_type: scope-amended
created_at: 2026-12-04T14:32:26.240Z
actor: codex
owner: codex
base_revision: "4609deeab442f336c2b65a428e616b6e4ab1dd08"
server_revision: null
---

Under the owner-approved FDEC-032 software overlap, extend the existing
test-only selected worker fixture and Python binding to exercise the ordinary
submit/classify request lifecycle using only a single fixed synthetic message.
The binding must reject changed raw input and HTML before normalization or
queueing; the core fixture constructs its own constants and exposes no general
message submission or admitted-model constructor. Include the directly needed
`crates/core/src/runtime/selected/synthetic.rs` fixture and tests alongside the
Python binding and its tests. The default wheel must contain no fixture factory.
Do not process real messages, load trained weights, configure model authority,
activate FDFiles or release artifacts. Preserve existing records and APIs.
