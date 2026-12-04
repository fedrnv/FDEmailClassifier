---
schema: fdtasks-event/v3
event_id: d1577e77-1283-4c00-93e4-9c1fbb09b89f
task_id: FDEC-032
event_type: scope-amended
created_at: 2026-12-04T15:50:33.720Z
actor: codex
owner: codex
base_revision: "e44b9a2b3a5d80b062fc28a6164fd84f5b3506e0"
server_revision: null
---

Continue the owner-approved Python software overlap by exposing the existing
Rust signed-status authentication and in-process revision observer through a
typed Python interface for the future FDFiles integration. Require explicit
caller-provided issuer and installation, preserve bounded canonical signature
verification, reject rollback and equivocation, and use only synthetic keys and
status documents in tests. Authenticated status is not a trusted current
pointer, legal permission, runtime admission or a publication fence. Do not
configure an issuer, load trained weights, process real mail, activate FDFiles,
run CUDA or release artifacts. Scope is limited to the Python binding, tests
and direct SDK documentation.
