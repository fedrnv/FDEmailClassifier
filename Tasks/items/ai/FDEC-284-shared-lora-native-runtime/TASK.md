---
schema: fdtasks-spec/v3
id: FDEC-284
title: "Add an internal shared-base LoRA CPU backend"
type: Task
area: ai
component: shared-lora-native-runtime
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-276, FDEC-279, FDEC-283]
created_at: 2026-12-06T02:05:52.521Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Implement and verify an opt-in internal CPU backend that shares one protected base model across isolated LoRA and security contexts."]
  packets: ["Add the private native and Rust ownership boundary with role-specific contexts, fail-closed guards and focused synthetic tests as one internal contract."]
  independent_acceptance: false
  boundary_reason: "Native sharing, immutable leases, context isolation and denial of unqualified role capabilities must be delivered and tested together."
---

# FDEC-284 - Internal shared-base LoRA CPU backend

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. FDEC-283 demonstrated a private CPU shared-base diagnostic
with two selected LoRA adapters. Implement a crate-private, explicitly opt-in
Linux CPU backend capable of retaining one protected base, up to two protected
LoRA adapters and independent contexts for any nonempty subset of two general
providers and the unadapted security encoder. No public admission or model-use
authority is created by this internal facility. Other targets and existing
builds retain current behavior.

Use a single native base allocation, role-specific contexts and correctly scoped
adapter ownership. For each requested role load exactly its adapter, use fixed
scale 1.0, clear per-request KV state and retain all immutable input leases
until the final context and adapter have been destroyed. Preserve non-Send and
non-Sync thread ownership. Reject missing, mutable, unsealed, mismatched,
invalid or duplicate inputs and unsupported device/configuration; partial
construction must close all native objects without invalidating existing models.
The internal facility must not grant an evaluated-general tokenizer capability
for base+adapter merely from caller-supplied paths or digests. Leave general
span guard fail-closed until a later signed role binding qualifies it. Only an
independently qualified original base may retain the existing unadapted
security guard. Existing default, GPU and public inference APIs must not gain a
new admission route. Preserve cancellation, context limits, CPU feature checks,
special-token handling and closed error behavior. Do not copy the prototype's
mutable context-swapping technique into the shipping ownership path.

Exercise the feature using the random-weight technical GGUF and two nonzero
random LoRA fixtures, not real mail. Test seven role subsets, repeated
interleaved generation and unchanged base security features, ownership after
other role handles drop, invalid adapter and sealed-file failures, cancellation,
limits and default behavior. Compare adapter isolation with standalone native
outputs where feasible and report limitations. No public host API, production
activation, signing, model admission, distribution, FDFiles integration,
real/historical mail, CUDA or pruning is included.

Allowed paths: `crates/core/Cargo.toml`, `crates/core/build.rs`,
`crates/core/src/inference`, this task's scripts, evidence and events and its
first closure version request. Retain all unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Feature, ownership and safety | Build Linux opt-in and default, check platform/guard boundaries, seven role subsets, malformed and unsealed inputs, drop orders | One shared base, independent protected leases and contexts, atomic failure, no new public admission or general guard capability. |
| AC-02 | Actual synthetic CPU behavior | Run native technical fixture with two nonzero adapters, interleaved calls and unadapted features, cancellation and context limits | Correct role isolation and deterministic repeated behavior; finite unchanged security features and safe failures. |
| AC-03 | Compatibility and evidence | Run focused existing inference checks and document build, fixture, cleanup and supported platforms | Existing default behavior stays unchanged and unqualified real use remains closed. |
