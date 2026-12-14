# FDEC-037 local verification

Source `b65553db28fe79a598ef360fd620d09e919b0bd5`, tree `394bac3f289c5c2f31316d7e69de2090321ed890`. Exclusive claim `75f4259c97ebcbc56616a30f8352312e818f928e` was published and read back.
The task used the owner-selected gpt-6.2-sol session with an enabled Windows
Administrator token, Rust and Cargo 1.98.0 on x86_64-pc-windows-msvc, and
synthetic inputs on numeric loopback. The closure proof binds the accepted
readiness, unchanged task, applicable exact rule bytes and task stream.

## Acceptance

- AC-01 and AC-02 passed with `cargo test --locked -p fdemailclassifier-server`
  (4 passed). The new real loopback test held two active jobs and four waiting
  jobs across both classification routes. These are HTTP-job caps, with one
  job per batch and separate SDK runtime resource limits. Both route shapes
  returned the existing 503 `classification_busy` when full. TCP disconnects
  while queued and active dropped their waiting and backend futures, and the
  next waiting job reused the active slot in queue order. A retry of rejected
  input returned the expected result. The test verifies two distinct batch
  results in order, and a backend timeout after the first result returns only
  the stable 504 error. Invalid batch input at saturation returned the existing
  422 and left metrics and submissions untouched.
- The same server suite passed the existing metadata, loopback and schema
  fixtures, input and size bounds, synthetic classifier output, authorization
  revocation and no-partial-result behavior. The result and OpenAPI fixture
  and documentation bytes were preserved. The scheduler records fixed counts
  and cumulative durations. Metrics and error bodies omit synthetic input
  markers, and inspection of the changed production source found no message
  logging. The host can obtain its read-only handle through
  `HostClassifier::metrics` before serving.
- `cargo test --locked -p fdemailclassifier-core --lib sdk_v1::tests --features synthetic-fixtures -- --test-threads=1`
  passed four SDK tests, including a direct drop-to-worker-cancellation check.
  The first supplemental run with default parallelism passed that drop test
  and returned ResourceLimit in three pre-existing fixtures competing for their
  shared synthetic runtime budget. The serial invocation matches that budget.
  The live adapter awaits the SDK future directly in the HTTP job.
- `rustfmt --check --edition 2024 crates/server/src/lib.rs crates/server/src/main.rs`,
  `cargo clippy --locked -p fdemailclassifier-server --all-targets --no-deps -- -D warnings`,
  and `git -c core.autocrlf=false diff --cached --check` passed. The native
  `powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root <absolute-checkout>`
  check passed all 208 records on the implementation candidate. It checks
  repository compatibility under the native baseline.
- `cargo tree --locked -p fdemailclassifier-server -e features -i tokio` confirmed
  the pre-existing Tokio 1.54.2 `sync` feature, originally supplied by Hyper
  1.13.1. The server now declares the same feature directly for its semaphore.
  Cargo.lock stayed at SHA-256
  `a8f67ec93f1649c7218d98f6f6824e66ffe75c26f01a8078f471fe2265ee7a1d`.
  [Tokio semaphore contract](https://docs.rs/tokio/latest/tokio/sync/struct.Semaphore.html).
- Cargo-deny 0.22.3 executable SHA-256
  `634edbb3b40146edad493c73167f40d39f83635488282b2ee16ce122119b2552` matched
  the verified official archive. `cargo deny --locked --manifest-path Cargo.toml --config deny.toml check licenses`
  passed, with the existing unused Python-only exception warning.
  `cargo deny --locked --manifest-path Cargo.toml --config deny.toml check advisories`
  returned exit 1 for the existing RUSTSEC-2026-0620 Dalek 4.1.3 finding.
  That affected backend requires nightly for 4.1.3. The local stable build
  emitted 64-bit and simd cfgs, with no nightly or AVX-512 cfg. Distribution qualification
  remains outside this local result.
  [Official RustSec advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html).

## Cleanup

The test runtime and synthetic sockets exited with the test process and the
managed build target was removed. The published implementation worktree was
verified clean and removed through Git before recording closure. The closure
publication uses a separate managed temporary checkout. Earlier retained
artifacts belong to their recorded owners and blockers. The separate D006
targeted gate and independent review remain required for Epic closure.
