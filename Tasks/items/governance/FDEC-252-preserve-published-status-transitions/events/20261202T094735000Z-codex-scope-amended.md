---
schema: fdtasks-event/v3
event_id: 252ade40-eaa7-460c-aa9b-8db6de6a8ae7
task_id: FDEC-252
event_type: scope-amended
created_at: 2026-12-02T09:47:35.000Z
actor: codex
base_revision: "75085a3bbe524220f8a0f2e6beaf2406d27ee6f0"
server_revision: null
---

After interpreting the exact status records, repository projection reaches a
second failure: `Multiple active development Epics`. The owner explicitly
authorized D003/D004 concurrent software development in the immutable D004
event `20261202T072929715Z-codex-scope-amended-26e6f997.md`, canonical SHA-256
`f30c553bc3207926ca761dea733461a402ddd676c51b2c2c0dea907ceefe1330`.

Extend the single ledger-restoration outcome to recognize this exact published
two-Epic exception during repository projection. This supersedes the task's
exclusion of owner-exception interpretation only for that projection. Reject
other simultaneous Epic combinations and altered or unpublished exception
records. The native admission checks, D003 and D004 closure, real-model rights,
privacy, review, integration and release gates are not relaxed or qualified.
The focused validation covers both accepted and rejected projections, with no
change to normative rules or a claim of general 5.7 scheduler support.
