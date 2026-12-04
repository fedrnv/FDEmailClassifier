---
schema: fdtasks-event/v3
event_id: 5dd4a320-3e48-403e-8110-664a7998d3ea
task_id: FDEC-025
event_type: scope-amended
created_at: 2026-12-04T10:24:23.062Z
actor: codex
owner: codex
base_revision: "57995c2e06aa178b82571ad1f9f462548543429f"
server_revision: null
---

Include the direct Rust dependency and workspace lockfiles needed for a
synthetic-only, offline signature and scope-checking primitive for future
selected-bundle verification. The primitive does not configure a trusted issuer,
issue an admitted bundle, open weights, decide legal rights or activate mail.
It must fail closed on missing/invalid signatures, mismatched model/installation,
expired or revoked claims and untrusted status, with no production issuer or
real key. This is bounded registry verification work under the existing D004
software exception; actual-model admission, real mail and release remain gated.
