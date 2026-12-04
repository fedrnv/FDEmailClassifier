---
schema: fdtasks-event/v3
event_id: 9ad4ad05-6f28-4ffe-b99d-14585f43b586
task_id: FDEC-025
event_type: scope-amended
created_at: 2026-12-04T12:29:27.187Z
actor: codex
owner: codex
base_revision: "a471a67de650d45d1e7c4a5ffeda7aecdb50ad77"
server_revision: null
---

Continue owner-approved D004 software work by retaining the exact immutable
selected candidate together with its preliminary manifest, description,
installation, issuer and grant identities, and providing a fresh signed-status
recheck against those identities. Verify on synthetic files and keys only.
This opaque preliminary value is not runtime admission and cannot prove that
caller-supplied issuer, status pointer, revision floor, clock or language policy
is trustworthy. Do not expose an automatic activation or grant real use. Actual
snapshot admission, evidence/rights review, FDFiles activation and D003 closure
remain separately gated. Preserve all prior accepted records and APIs.
