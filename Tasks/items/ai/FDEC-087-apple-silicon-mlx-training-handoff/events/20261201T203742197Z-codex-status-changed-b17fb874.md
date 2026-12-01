---
schema: fdtasks-event/v3
event_id: b17fb874-d0e8-412c-afae-82146cd8d3b6
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-01T20:37:42.197Z
actor: codex
base_revision: "96b9f8497ef49fa50e7855573fba86b8bd470185"
server_revision: null
---

Blocked -> Blocked. Source-only admission of all three selected-fit source
identities passes for both purposes under the current policy. Current Gemma
source descriptor and audit hashes differ from both historical split manifests;
the other two source bindings match. This does not replay inputs, establish
consent, or clear model redistribution. The bounded checks and limitations are
in `evidence/selected-provider-source-rights-recheck-v1.md`, SHA-256 `299a993e4af1ee39599099adf09fd22135c5280271edfe189884b40d38943e27`.

Next: determine whether the owner can provide a current matching consent and
review authority and whether the accepted exact producer/current source
binding permits a compliant return. Preserve the existing historical split and
source-policy records. No inference, publication, FDFiles activation or task
closure is implied.
