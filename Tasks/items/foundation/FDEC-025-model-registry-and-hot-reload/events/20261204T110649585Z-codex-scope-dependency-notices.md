---
schema: fdtasks-event/v3
event_id: a74bdd94-a98c-4cea-a7bc-e1d8f2af5254
task_id: FDEC-025
event_type: scope-amended
created_at: 2026-12-04T11:06:49.585Z
actor: codex
owner: codex
base_revision: "041afe69903efeb89edcd2a6c20f35320c374258"
server_revision: null
---

Include the directly necessary exact-version dependency audit and unmodified license notices under `docs/api/` for the verifier's newly introduced locked crates. This satisfies the existing third-party inventory requirement before including dependencies; the existing FDEC-258 audit covers the two dalek BSD crates. Limit the audit to this candidate's graph delta, retain registry checksums and licensing conditions, and keep the separate full-graph FDEC-047 and release gates open. This does not authorize actual model use, real email or a new signer.
