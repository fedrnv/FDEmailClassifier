---
schema: fdtasks-event/v3
event_id: 38dfbe39-0d8c-484b-905a-53660cc36808
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-04T15:30:00.000Z
actor: codex
owner: codex
base_revision: "63ec181a52ed6c1ef0dff2a3a8dc13da17230bd1"
server_revision: null
task_sha256: "ef5a8045cde6b16fb179b748b2138bbdb6c13649e5dc059ba406ffe01ffe1b06"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> Blocked. An independent bounded search inspected the objects in the
available readable source bundles and checked local stores and the available
authorized VPS for the selected calibration commits. The other VPS was
unreachable. A different-digest bundle could not be indexed due to corruption;
its contents remain unknown. Published evidence:
`evidence/calibration-source-bundle-search-v1.md`, SHA-256
`e210ab45826b3eab5e6992cf28e760517bc7690cf5f2d6dba847594f71cef767`.
The rights and actual admission limitations remain unchanged. Preserve all
original bundles and previously denied cleanup targets.

In a new task-scoped turn continue the owner-approved software work. An
independent review identified that authentic signed status and the decision
to use an unrevoked grant are coupled: evaluate a separately authenticated
status and bounded rollback detection under FDEC-025. In-memory observations
alone cannot establish a trusted current status, survive restart or fence
FDFiles publication. Do not claim real admission or activation.
