---
schema: fdtasks-event/v3
event_id: dc79e641-d40f-44eb-9ace-37cea55a1d3a
task_id: FDEC-037
event_type: scope-amended
created_at: 2026-12-14T20:48:16Z
actor: codex
base_revision: "ffaff51e2f05d2b91d0328c843f24b818abbdbaf"
server_revision: null
task_sha256: 37fd37e08f234cdbf13b1530f53955a4c2780835c9068321e7c31d007129bc02
---

Under the owner-authorized objective, add crates/server/src/lib.rs for normal REST routing and in-process metrics, crates/server/src/tests.rs for direct loopback checks, and crates/server/Cargo.toml to declare direct use of the already-resolved Tokio sync feature. The package graph, lock, REST contract, schema, auth and deployment boundaries are preserved.
