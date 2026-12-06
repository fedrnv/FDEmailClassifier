---
schema: fdtasks-spec/v3
id: FDEC-285
title: "Bind shared LoRA profiles to verified model components"
type: Task
area: ai
component: shared-lora-signed-binding
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-276, FDEC-279, FDEC-284]
created_at: 2026-12-06T02:46:48.748Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Prepare an internal shared-base LoRA profile bound to the exact verified manifest and retained protected component snapshots."]
  packets: ["Verify the selected base and role-specific adapters, retain exact profile snapshots under the registry budget, and bind their identities to a repeatable signed-use observation with fail-closed tests."]
  independent_acceptance: false
  boundary_reason: "Signed selection, retained component ownership, role identity and observation rechecks form one coherent non-admitting preparation boundary."
---

# FDEC-285 - Shared LoRA verified binding

## Goal and scope

The owner prioritizes model optimization before integration, excluding pruning
and CUDA. FDEC-284 introduced an internal shared-base CPU backend, but the
selected-model manifest and use observation bind only merged providers and the
original base. Implement an internal preparation boundary for the seven nonempty
role subsets that binds the exact manifest-selected base and per-provider LoRA
adapters to the corresponding signed-use observation and immutable registry
snapshots. Use the existing exact manifest paths for the selected base and
`providers/833_step650/adapter-f16.gguf` and
`providers/1234_step960/adapter-f16.gguf`. Fixed adapter scale is 1.0; do not
infer a general capability, legal authority, equivalence or quality from hashes.

Authenticate the original manifest through the existing independently verified
manifest selection boundary, bind the original classifier and current signed
language/use observations, and retain only one base plus requested adapter files.
Keep their digest, length, role and profile in a non-forgeable internal binding;
validate the whole existing selected metadata and stream-verify omitted original
models as required by the existing candidate boundary. Omitted adapters must
not be available by expanding a profile. Recheck the signed manifest, issuer,
grant, language and status using the existing observation on each explicit
recheck; a failed check must not preserve a usable previous observation. Reject
missing, duplicate, malformed or swapped identities, signed-size mismatches,
changed source bytes, mixed candidates, unselected role use, resource overruns
and partial failures. Retained native files must have immutable Linux leases
whose budget reservations outlive every reference. Reject unsupported platforms
for native preparation; leave existing non-shared paths and defaults unchanged.

Use synthetic signed documents and model byte fixtures to test all profiles,
tampering, budget rollback, lifetime and recheck behavior. A signed hash is not
proof of permission, accuracy or equivalence. Do not expose a public worker,
open the FDEC-284 backend, grant general guard capabilities, run live mail,
distribute weights, deploy, publish a release or change FDFiles in this task.
Actual runtime connection, qualification and measurements are later work.

Allowed paths: `crates/core/src/models/selected.rs`,
`crates/core/src/models/selected`, this task's scripts, evidence and events and
its first closure version request. Retain all unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Signed manifest and exact role/profile binding | Focused synthetic signed-manifest tests for all seven subsets, missing, duplicate, malformed, swapped and tampered files and invalid signed sizes | Each requested role binds only its verified base and adapter; legacy defaults stay unchanged and unsupported material fails closed. |
| AC-02 | Immutable leases and bounded resources | Linux tests for sealed snapshots, selected-only retention, budget exhaustion and partial rollback, profile expansion and drop order | Exact leases and reservations remain valid to final drop; no unselected adapter is retained or usable. |
| AC-03 | Current observation and compatibility | Synthetic issuer, grant, status, language and mixed-candidate rechecks; existing selected manifest/profile tests and default build | Failed rechecks invalidate previous observations; existing non-shared paths behave unchanged, no admission or worker capability is created. |
