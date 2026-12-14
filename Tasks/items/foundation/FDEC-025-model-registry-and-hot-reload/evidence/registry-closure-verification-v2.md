# FDEC-025 model registry and hot reload verification

FDEC-025 resumed its published Codex ownership after FDEC-EPIC-D003 closed
in 23d3ee1c5f0633a6b1b2c923eb63b18f784ad7d6. D004 is Active. The task has no item dependencies. This work
used manual FDTasks 5.13 policy 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a with the native 5.6 baseline
retained. The exact-base readiness record is 6f41f27ac7a6d1cda11ee8d1d54f89f255969411bb67be9b73caba7de64e05fb.

## Source and acceptance

The published execution base is fc22a9e1721ffaaf08c049d5f3439d914f06c293 and its tree is ba6bdf31a9f8b8d4783d4c2d8f1ef9c11b813b5e.
The core crate tree is ab29df89d2dcae49b556fda9afb76f10b565b512. The configurable process-local registry
was implemented and tested in the published registry checkpoint
and further bounded by FDEC-253. The private rechecked transfer was
published in 9cadafbb09714553d433030dbdc13fd1bd353bcc. The later
FDEC-026 work published the worker consumer in
bb8ffef749e751a549cc697d9b2a1163ef7e12f7 and host-controlled startup in
30e4d89357b9d7c424498e1c84bb928f9bdc612a. No product-source change was
needed for this verification closure.

| Criterion | Command | Result |
| --- | --- | --- |
| AC-01, AC-02 | cargo test --locked -p fdemailclassifier-core --lib models::tests:: | Windows x86-64 MSVC, 13 passed. |
| AC-01, AC-02 | cargo test --locked -p fdemailclassifier-core --features llama-cpp --lib models::tests:: | Ubuntu 24.04 WSL2 x86-64 CPU, 17 passed. The fixture-dependent test was run separately. |
| AC-01, AC-02 | cargo test --locked -p fdemailclassifier-core --features llama-cpp --lib models::tests::synthetic_cache_candidate_loads_before_atomic_activation -- --ignored --exact | Linux CPU, 1 passed. |
| AC-02, protected transfer | cargo test --locked -p fdemailclassifier-core --lib models::selected::tests::native_transfer_rechecks_the_retained_candidate_before_consuming -- --exact | Windows x86-64 MSVC and Linux x86-64 CPU, 1 passed on each. |

The first three rows reuse the accepted FDEC-253 results on
8db4c28048502e8d6a23e06fb46bcb688b7b24ab. The Git diff from that source
to the execution base is empty outside append-only task records.
The manual policy, manifests, Cargo.lock, core tree, Rust/Cargo 1.98.0,
local dependency pin and synthetic input identities are unchanged.
The source verification is
../../FDEC-253-bound-registry-snapshot-memory/evidence/snapshot-memory-verification-v2.md,
SHA-256 ce14a980d726e9ce756d1827a47d6c587a5b22480fd01a19129bcf540cd494b5.
Its Linux native check used the clean llama.cpp revision
29b52d398b294509746ec0a3f28948a3107c0213 and synthetic GGUF SHA-256
88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604,
built offline without CUDA.

The tests cover configurable byte limits, checksum rejection, retained
views, prior-selection rollback and a concurrent activation race where
one revision wins and one reports a conflict. They exercise explicit
errors for invalid, unavailable and oversized artifacts and failed
validation while preserving the previous selection and revision. Linux
also loads a sealed synthetic candidate before atomic activation and
keeps the previous runtime usable after rejected replacement. The
protected-transfer test uses deterministic synthetic trust inputs and
exercises wrong issuer, mismatched identities, failed refresh
invalidation and final reservation release.

The registry remains offline and process-local. Only synthetic inputs
were used. Actual model admission and rights, real mailbox data, CUDA
and external integration retain their separate authorization. The
D004 targeted gate and independent review remain separate tasks.
The historical checkpoint review applies to its original protected
transfer candidate.

Fresh Windows and Linux test output hashes are 46866d0edb35539db3491a2d803ae9ebc297afd3739ec14879e5e1273743515e and 3b29731aa292e58b5df6b3521d690a0c2c1620e67635b22fbb8150f516eb35a9. The Linux source archive SHA-256 is 0dae5713c0c5b11303d302128e2a1caa8aa29fbeb9fd571b70363c47f9ea79db. Both tests used Rust/Cargo 1.98.0 and offline Cargo. The Linux test reused the FDEC-253 toolchain and lockfile-vendored crates, exited zero and emitted two existing optional-binding dead-code warnings. The Windows test runner logged a complete successful result. Its PowerShell capture wrapper was stopped after Cargo and the test runner had exited because the wrapper did not return.

Disposable task worktree and owned test outputs are removed after the
GitHub readback. Reusable caches and earlier denied targets are retained.
