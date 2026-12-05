---
schema: fdtasks-spec/v3
id: FDEC-275
title: "Add an opt-in accelerated x86-64 CPU build"
type: Task
area: ai
component: native-cpu-acceleration
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-274]
created_at: 2026-12-05T19:16:29.397Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Provide a safely selectable accelerated CPU backend build for compatible Linux x86-64 hosts."]
  packets: ["Implement, expose, document and verify a guarded optional accelerated backend while retaining the portable baseline."]
  independent_acceptance: false
  boundary_reason: "The accelerated build, runtime capability guard and direct compatibility checks are one safe selectable backend contract."
---

# FDEC-275 - Opt-in x86-64 CPU acceleration

## Goal and scope

The owner prioritizes model optimization before integration, excluding pruning.
FDEC-274 found the generic CPU backend dramatically slower than a separately
built accelerated candidate, but that diagnostic candidate is not the shipped
backend. Provide a deliberately selected Linux x86-64 native CPU build using
pinned llama.cpp AVX/AVX2/FMA/F16C/BMI2 support, without changing the existing
portable default. Expose the option through the Python native build feature.
The CPU requirements and lack of automatic migration between separately built
artifacts must be explicit. Unsupported targets must reject the build, and the
accelerated build must reject unavailable CPU/OS features before native backend
entry, including GPU availability queries. Verify that an incompatible machine
can start and fail closed, including native initialization before the guard; a
simulated predicate alone does not establish that property. Do not silently run
incompatible instructions or relax admitted model identity and token guards.

Use the existing pinned source verification and stable ABI; keep CUDA, dynamic
backend search, external inference, pruning, real mail, private model weights,
public model redistribution, deployment, release and FDFiles integration outside
scope. Retain the normal baseline for unsupported hosts. Qualify accelerated
features and their platform restrictions honestly; no synthetic fixture result
establishes model accuracy, release readiness or a real-mail grant.

Allowed paths: `crates/core/Cargo.toml`, `crates/core/build.rs`,
`crates/core/src/inference/`, `bindings/python/Cargo.toml`, and this task's
scripts/evidence/events and first closure version request. Focused local tests
may use the existing random technical GGUF and the authorized Linux VPS.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Baseline and explicit accelerated build | Build/check both feature combinations and inspect CMake cache and compile flags on Linux x86-64 | Baseline remains portable; accelerated flags and Python feature are explicit; unsupported targets reject the option. |
| AC-02 | Unsupported CPU and OS feature state | Test each missing feature and execute the accelerated artifact on an emulated or actual unsupported CPU, including process startup and all native entry paths | No unsupported instruction executes; backend fails closed before native calls; baseline remains available separately. |
| AC-03 | Compatible CPU with synthetic model | Run focused inference tests and technical-model load, generation and sealed-file checks with both builds | Native ownership and guards are preserved; accelerated path runs and baseline behavior remains available, without any real-mail or quality claim. |
