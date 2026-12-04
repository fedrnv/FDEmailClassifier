# Fixed-input selected runtime boundary

At execution base `fbbbdecee6fd58c1f3ff332fdda6aac6dd2f591e`, add a
`synthetic-fixtures` core feature, disabled by default, for downstream SDK
integration verification. It constructs fixed, synthetic subject and body text,
mock providers and security heads internally and submits them to the actual
selected worker. Callers cannot supply mail, model paths, weights or authority.
The returned synthetic request retains the worker and exposes independent
read-only start and cancellation handles while the waiter owns the request.
The fixture has its own bounded resource budget, separate from actual sessions.
Its artificial output must never be treated as classification of a real message.

Windows local CPU; no trained model, real mail, CUDA, external deployment or
model admission:

- `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures
  runtime::selected --lib`: PASS, 10 tests, including the fixed synthetic route,
  selected composition and cancellation after generation starts on a separate
  waiting thread.
- `cargo test --locked -p fdemailclassifier-core runtime::selected --lib`: PASS,
  nine tests with the fixture feature disabled. A normal `cargo build --locked
  -p fdemailclassifier-core --lib` and a Rust compiler probe of
  `runtime::selected::synthetic` confirmed that the module is absent by default.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features
  synthetic-fixtures -- -D warnings`, `cargo fmt --all -- --check` and
  `git diff --check`: PASS.

The initial candidate failed to compile because a non-Send model collection
was moved across threads; creation was moved into the worker. A subsequent test
failed with `ResourceLimit` when the next fixture started before asynchronous
worker shutdown released its permits; the fixture was given an independent
bounded budget and the test now waits for release. Both affected checks passed
after correction. The test does not establish Python, FDFiles or real-model
integration; those remain the next separately owned tasks.

Reviewed Git blob IDs: `crates/core/Cargo.toml`
`f89bd87aa935f9063b1338f39d377c391fe17a9b`, `runtime/selected.rs`
`a0fd445c4f562c91ab970fc68e60bbb1e0829c00`,
`runtime/selected/synthetic.rs` `d33d2907dd5209b4a8018e5291885e0a51188941`.
Previously denied cleanup targets were not touched. Actual-model qualification,
rights, FDEC-026 closure, FDFiles activation and release remain open.
