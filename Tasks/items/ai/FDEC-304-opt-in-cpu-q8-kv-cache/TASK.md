---
schema: fdtasks-spec/v3
id: FDEC-304
title: "Add an opt-in CPU Q8 KV cache"
type: Task
area: ai
component: opt-in-cpu-q8-kv-cache
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-282, FDEC-293, FDEC-301, FDEC-302, FDEC-303]
created_at: 2026-12-06T18:09:45.571Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Provide a safely bounded optional Q8 CPU key/value cache with direct native verification."]
  packets: ["Implement the opt-in CPU cache mode and verify actual causal, security-feature and noncausal execution and failure boundaries against the default."]
  independent_acceptance: false
  boundary_reason: "The cache mode is usable only with its direct native compatibility and security-feature checks."
---

# FDEC-304 - Opt-in CPU Q8 key/value cache

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. Add an explicitly opt-in build configuration for CPU inference
using Q8_0 K and V runtime caches and the pinned backend's required Flash
Attention, keeping F16 cache and existing behavior as the default. Do not alter
model weights, prompts, token or security guards, calibration, signed status,
context limits or output contract. Preserve GPU behavior and existing CPU
microbatch and shared-LoRA options. Unsupported architectures, dimensions or
unavailable Flash Attention must fail closed without silently switching the
requested cache format, truncating inputs, leaking owners or exposing partial
results. Keep full physical microbatch recreation for noncausal contexts.

First prove the pinned backend and candidate on random-weight technical GGUFs
and synthetic adapters; no selected trained model or real mail is needed for
this task. Verify actual effective cache type and attention mode through
bounded test-only instrumentation rather than assuming requested parameters
were honored. Compare a default CPU build and the candidate on the same short,
512/513-token and long invented inputs, including generation, independent
security embeddings/final-128 behavior, noncausal execution, cancellation,
context overflow, invalid or unsupported cache and resource teardown. Finite,
repeatable outputs and explicit numerical differences must be reported; do not
assert general equivalence or relax security thresholds to hide differences.
Use separately bounded CPU processes and measure observed memory and time where
feasible; synthetic fixtures cannot establish production capacity or accuracy.

If the pinned backend cannot safely expose or execute the requested cache,
retain the failure and stop before adding an unsafe feature. No real/historical
mail, selected weights, CUDA, pruning, model distribution, production service,
FDFiles integration or release is authorized. Obtain independent technical
review. Publish code and aggregate technical evidence only.

Allowed paths: `crates/core/Cargo.toml`, `crates/core/build.rs`,
`crates/core/src/inference`, `bindings/python/Cargo.toml`,
`bindings/python/README.md`, this task's scripts, evidence and events, and its
first closure version request. Preserve unrelated work and accepted records.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Explicit opt-in and compatibility | Inspect feature wiring; build default, portable and AVX2 CPU configurations, check GPU/default invariance and unsupported settings | Q8 K/V with required attention occurs only for explicitly selected CPU builds; unsupported inputs fail closed and context and guard authority remain intact. |
| AC-02 | Actual CPU generation and security features | Random causal and noncausal technical GGUFs, synthetic shared adapters, short/long inputs and lifecycle/failure checks against default | Effective cache and attention are observed; no truncation, missing embedding, unsafe assertion, leaked owner or partial output; numerical changes and limitations are explicit. |
| AC-03 | Resource evidence and review | Isolated matched CPU runs, targeted existing tests and separate independent review | Report actual technical-model resource observations and incompatibilities without asserting selected-model accuracy, production capacity or rights. |
