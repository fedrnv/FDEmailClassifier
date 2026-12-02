---
schema: fdtasks-event/v3
event_id: 474864a0-72b4-457a-879c-568415445095
task_id: FDEC-026
event_type: scope-amended
created_at: 2026-12-02T11:29:14.000Z
actor: codex
owner: codex
base_revision: "1f17af7df89224a07a82a625fc0eebf7e0c9fa18"
server_revision: null
---

Include the direct module export and inference/classifier interfaces, native
adapter and focused tests needed to propagate cancellation into the owned model
session. The existing model trait has no cancellation method and its native
decode cannot otherwise observe a running request's cancellation or deadline.
The upstream abort callback documents CPU-only interruption, so GPU cancellation
must be described and tested according to actual backend capabilities; no hard
GPU preemption or CUDA support is implied. This is the same FDEC-026 outcome,
not an authorization for real model admission, mail processing or release.
