---
schema: fdtasks-event/v3
event_id: e77a318f-ea73-4370-a6ce-b5dcd83e2bd7
task_id: FDEC-038
event_type: scope-amended
created_at: 2026-12-14T21:07:52Z
actor: codex
base_revision: "a911ba41210f068c90699f29b40ce7b7ac91679a"
server_revision: null
task_sha256: fef4d7d389bfae152e332142b03da10776d82222b03517782b4abe2edcfb6a0b
---

Under the owner-authorized objective, add crates/server/src/lib.rs to wire request authorization on normal classification routes, crates/server/src/tests.rs for their real loopback boundary checks, schemas/rest-api-v1.openapi.json and docs/api/rest-api-v1.md to synchronize HTTP security and errors, and crates/server/Cargo.toml and Cargo.lock solely for direct dependencies on the already locked sha2 0.10.9 and subtle 2.6.1 packages for fixed digest comparison. The credentials are provided by the embedding host. Standalone metadata remains available and src/main.rs is outside this scope addition.
