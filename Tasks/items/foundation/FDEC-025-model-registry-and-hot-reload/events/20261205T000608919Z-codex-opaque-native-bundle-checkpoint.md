---
schema: fdtasks-event/v3
event_id: 02b8d56d-9b76-4f43-b417-63109b9e6a38
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-05T00:06:08.919Z
actor: codex
owner: codex
base_revision: "fce6312a89c63524c11a2166aeb057d7c6c12f1e"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Published the production-build opaque preliminary
native bundle in fce6312a89c63524c11a2166aeb057d7c6c12f1e. Evidence: evidence/opaque-native-bundle-v1.md,
SHA-256 8f549e25d70702fa1c0183e402392ca56e915545f3ad31b9ef2606366a3db188. Focused Windows/Linux synthetic tests and independent
technical review passed; fork of the new object remains untested. The bundle
does not issue admission or start inference. D003, model rights, current trust,
actual-model validation, FDEC-025 closure and release remain open.

In a new task-scoped turn refresh both repositories and resume the published
FDEC-032 owner claim to bind this opaque object to its exact held candidate in
Python. Preserve the existing candidate permit, bounded allocations, same-
process guards and child-drop behavior; test with synthetic fixtures only.
No public classifier constructor or admission may be inferred from this step.
Do not use trained weights, real mail, CUDA, live activation or release.
Preserve audit fixtures and previously denied cleanup targets.
