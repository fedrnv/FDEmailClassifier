---
schema: fdtasks-event/v3
event_id: 7d7c675b-11eb-4b9f-9f90-44193fd817ce
task_id: FDEC-026
event_type: scope-amended
created_at: 2026-12-04T09:24:44.147Z
actor: codex
owner: codex
base_revision: "1f0edba5d5e96d9e24ce7eb6dd1b21a924fb5e9f"
server_revision: null
---

Include `crates/core/Cargo.toml` solely to declare a disabled-by-default
synthetic test-fixture feature for the existing runtime scope. This permits
future direct Python and FDFiles boundary testing of the actual selected worker,
cancellation and composition with fixed synthetic inputs and synthetic models.
The fixture must not accept caller mail or issue an admitted bundle, and normal
builds must not expose it. This supports the existing FDEC-026 concurrency
outcome; no actual-model admission, real mail, release or CUDA is authorized.
