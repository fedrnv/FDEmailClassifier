---
schema: fdtasks-spec/v3
id: FDEC-290
title: "Bind private shared tokenizer guards to exact role tuples"
type: Task
area: ai
component: scoped-shared-tokenizer-guard
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-279, FDEC-287, FDEC-289]
created_at: 2026-12-06T05:03:44.145Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Enable an explicitly provisioned private tokenizer guard only for an exact sealed shared base, adapter, role and purpose."]
  packets: ["Validate a protected build-time tuple list, bind exact sealed native identities and contexts to the existing guard, and verify default denial and tuple isolation."]
  independent_acceptance: false
  boundary_reason: "A private qualification is safe only when strict provisioning and the native exact-role enforcement are delivered and checked together."
---

# FDEC-290 - Scoped shared tokenizer guards

## Goal and scope

The owner prioritizes CPU optimization before integration, excluding pruning
and CUDA. FDEC-289 opens a shared quantized base with isolated LoRA contexts but
intentionally denies every guard. FDEC-279 qualifies exact separate model files,
not a shared base-plus-adapter tuple. Provide an independent Linux opt-in
owner-private build-time list for shared tokenizer guards: an exact base digest,
exact adapter digest, provider role 833 or 1234 and general purpose; or an exact
base digest, no adapter, unadapted security role and security purpose. Default
builds deny all derivative shared guards; the previous FDEC-279 single-model
list cannot qualify shared tuples. Never read qualification from a request,
model manifest, signed-use grant or public configuration.

Require strict bounded parser with no ambiguous, duplicate, zero or malformed
identities; enforce owner-only no-follow file/target checks and private build
rechecks equivalent to FDEC-279. Bind guard capability only after checking exact
sealed native input identities and fixed role slots. Cross-role, swapped/missing
adapters, alternate base/purpose, unsealed inputs, and any extra adapter for the
security role fail closed. Keep F16 behavior intact and no production role
handles or classifier outputs are added. Qualification permits only the
existing native tokenizer/span check; it does not grant model use, prove current
rights, model quality, correct prompt selection or authorize mail.

Use random technical Q8 GGUF and nonzero synthetic adapters with known identities
and invented inputs to test default denial, explicit exact tuple allow, wrong
tuples, special markers, safe ordinary input, Unicode/boundary checks, role
isolation, cancellation and release. Verify protected build inputs and non-opt-in
artifact privacy. Independently review changes. No real model or mail, CUDA,
pruning, production deployment, distribution or FDFiles work. Q4 remains
unqualified unless separately assessed and tested.

Allowed paths: crates/core/build.rs, crates/core/src/inference, this task's
evidence/events and first closure version request. Preserve unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private tuple provisioning | Parser and Linux private-build safety tests | Only well-formed explicit role tuples in owner-private input are accepted; standard builds reveal and qualify none. |
| AC-02 | Shared exact role guard | Native technical Q8 paired-context tests | Exact base, adapter, role and purpose checks gate the existing span guard; swaps, unknowns, special markers and cancellation fail closed. |
| AC-03 | Compatibility and review | Original F16 tests, independent review, private artifact scan and non-opt-in build | Original behavior remains, private identities stay protected and no production admission or quality claim is made. |
