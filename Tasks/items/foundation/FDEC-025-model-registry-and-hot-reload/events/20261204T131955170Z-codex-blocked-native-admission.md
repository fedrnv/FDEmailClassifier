---
schema: fdtasks-event/v3
event_id: 3ff682c7-657e-4b93-82d8-0a6fe0c62341
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-04T13:19:55.170Z
actor: codex
owner: codex
base_revision: "5a829eb786bd84502745b943154f39e8b6abbca8"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Linux sealed copies now consume the originating
registry's budget through their complete library-managed native lease, and the
three selected files stage together with partial-failure recovery. Published
source `5a829eb786bd84502745b943154f39e8b6abbca8`;
`evidence/linux-native-copy-budget-v1.md` SHA-256
`1a9c3f4c43d57905c6aced54cd9556e4a7a4a26d7dd12db7e2b1399541b94453`.
Focused Windows and Linux tests and native technical-model checks passed; three
private-input tests were skipped. This does not issue model admission or bound
total process RSS. D003, trusted current authority, actual-model qualification
and FDFiles activation remain open.

In a fresh task-scoped turn refresh project state and continue the owner-approved
software and evidence path to real admission and FDS-844/845. The isolated
Linux VPS build cache and synthetic technical fixture remain available for reuse;
no trained weights, real mail, CUDA, deployment or release was used. Revalidate
ownership before further FDEC-025 work and do not retry rejected cleanup actions.
