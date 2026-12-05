---
schema: fdtasks-spec/v3
id: FDEC-268
title: "Select model roles in the local classifier runtime"
type: Task
area: ai
component: selected-model-runtime
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267]
created_at: 2026-12-05T15:15:00Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Run any nonempty subset of the three selected model roles in the Rust runtime with profile-bound, safely composed results."]
  packets: ["Implement and verify role-selective loading, resource reservations, routing, result binding and failure behavior as one runtime contract."]
  independent_acceptance: false
  boundary_reason: "Selective loading and result identity and output safety must hold together to avoid misrepresenting an omitted specialist or a different profile."
---

# FDEC-268 - Selectable model roles in the runtime

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and asked
the API to support one through all three selected roles. Implement the core
Rust runtime part of that outcome for all seven nonempty subsets of provider
833, provider 1234 and the base security encoder. Default existing entry points
to the current full profile. An explicit host-controlled profile loads and
reserves resources only for its enabled native models; it must not claim that
the preliminary candidate preparation has stopped retaining all snapshots.

Use the existing authenticated bundle and exact native model identities; do
not admit quantized hashes, weaken the model guard, alter authority or perform
real-mail inference. Host profile selection is a narrowing of the same bundle,
not an authorization decision. Bind the profile to request/result identity and
require a caller to compare the expected profile before accepting a partial
profile output. Preserve full-profile observation checks for existing callers.

When a general provider is missing, use the other provider's valid general
fields as a documented single-provider fallback. With no general provider,
return an abstained classification with empty topics, unknown priority and
review action while retaining only actually computed specialist assessments.
When the encoder is absent, security fields remain unknown; never copy
security claims from general-model output. Failed enabled components and
interruptions fail closed. No result or per-request setting may silently enable
another profile. This task does not expose a Python option, qualify a changed
profile's quality, apply quantized models or integrate FDFiles; those remain
subsequent work. Preserve existing source-level API where feasible and explicitly
record any material compatibility change.

Allowed implementation paths: `crates/core/src/runtime/selected.rs`,
`crates/core/src/runtime/selected/`, `crates/core/src/classifier/mod.rs`,
`crates/core/src/classifier/tests.rs`, and this task's append-only records and
first-closure version request. Use only synthetic models and invented inputs.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Every nonempty role subset and the empty selection | Focused Rust tests with counted synthetic loader and budget | Exactly selected roles load and reserve; empty is rejected; default full route remains unchanged. |
| AC-02 | Missing general and security roles, fallback and error paths | Focused synthetic routing and classification tests over all seven subsets and failures | Only enabled roles execute; absent security stays unknown; security-only output abstains safely; cancellation and errors fail closed. |
| AC-03 | Binding and existing compatibility | Focused Rust binding and legacy runtime tests | Result checks require the exact selected profile; existing full-profile callers keep the same behavior and trust boundary. |
