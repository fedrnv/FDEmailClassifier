---
schema: fdtasks-spec/v3
id: FDEC-282
title: "Add an opt-in bounded CPU microbatch build"
type: Task
area: ai
component: cpu-microbatch-optimization
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-275, FDEC-276, FDEC-280]
created_at: 2026-12-05T23:40:33.513Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Provide and validate an opt-in CPU physical microbatch limit without silently reducing the accepted context or weakening security boundaries."]
  packets: ["Build and expose a bounded CPU microbatch variant, preserve the existing default and validate long-input generation and security-feature behavior against the baseline."]
  independent_acceptance: false
  boundary_reason: "The opt-in build and direct comparison of both generation and security features are inseparable for safe use."
---

# FDEC-282 - Opt-in CPU physical microbatch optimization

## Goal and scope

The owner prioritizes non-pruning model optimization ahead of FDFiles
integration. The native CPU adapter currently assigns both logical batch and
physical microbatch the entire configured context. Add an explicit opt-in build
variant that caps the CPU physical microbatch at 512 tokens while retaining the
full logical batch and configured context. The default build stays unchanged.
Preserve no-GPU policy in these checks, existing model identity and tokenizer
guards, input limits, cancellation, ownership, output and security calibration.
Never silently truncate a message or substitute missing embeddings. Ensure a
non-causal attention model cannot reach the backend's unsafe split assertion:
fall back to the full physical batch or reject safely before inference. Keep
GPU behavior unchanged. The feature must compose with existing portable and
AVX2 CPU builds and be documented for Rust and Python build users.

Verify both short inputs and inputs exceeding 512 tokens through actual CPU
native execution: compare technical-model outputs and security features with a
baseline build, including the final-128-token feature behavior and context
limit and cancellation. Measure bounded CPU memory and observations on a
protected synthetic-only selected-model comparison if a narrow scoped rights
assessment supports it; retain mismatches, failures and limitations. Do not
claim byte equivalence or real-mail accuracy unless separately established.
No production deployment, real/historical mail, CUDA, pruning, public weights,
model admission or FDFiles integration. Never retry a failed candidate
unchanged.

Allowed paths: `crates/core/Cargo.toml`, `crates/core/build.rs`,
`crates/core/src/inference`, `bindings/python/Cargo.toml`,
`bindings/python/README.md`, this task's scripts, evidence and events, and
its first closure version request. Preserve all unrelated changes.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Opt-in build and compatibility | Inspect feature wiring; build portable and AVX2 combinations; run focused CPU configuration tests | Default full microbatch unchanged; opt-in is CPU only and never expands context or guard authority; unsupported attention fails safely or uses full batch. |
| AC-02 | Native long-input behavior | Exercise random technical model with short and more-than-512-token generation and security feature inputs, limits, cancellation and repeated calls against baseline | Valid behavior is preserved or any mismatch/failure is reported; no silent truncation, missing vectors or unsafe assertion. |
| AC-03 | Practical resource and quality evidence | On authorized private VPS use verified selected model weights and invented-only inputs with bounded CPU resources, compare baseline and opt-in memory, errors and matching aggregate outcomes | Report measurements and all failures with exact scope and limitations; no real-mail quality, deployment or release claim. |
