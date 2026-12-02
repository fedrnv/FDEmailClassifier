---
schema: fdtasks-event/v3
event_id: 91adc68b-6e45-49c5-b1d8-ae4ad8811a84
task_id: FDEC-022
event_type: status-changed
created_at: 2026-12-02T09:38:43.000Z
actor: codex
base_revision: "1cb629064d337365383438b7ebafc6cc2966e72d"
server_revision: null
owner: codex
---

In Progress -> In Progress. The opt-in Linux Vulkan backend and explicit CPU
fallback have passed local synthetic-model checks, including Windows CPU
regression checks. Evidence: `evidence/vulkan-backend-v1.md`, SHA-256
`25e3b7dc36a3a913b54d43e82fe8f58c06904b4cd17aeef32a14dff98776b4ec`.
The Vulkan check used a software driver and does not qualify physical GPU
hardware. CUDA and RPC remain disabled. No real model or FDFiles activation is
claimed. Next: assess closure against the accepted task and manual adoption
boundary, then prepare the registry handoff if closure is valid. The local
Windows toolchain and the authorized Linux fixture environment are available.
