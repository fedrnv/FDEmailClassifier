# FDEC-036 current REST verification and cleanup

- Verified closure base: b487bda2229fa4409718c5282e711902fc619bda
- Verified closure tree: 1a1bea5e8d42cb0030831e11c769b83ec1c13a25
- Original REST source: fb5ea0bada23ff29067b88aeb9077d87d37713e5
- Original REST source tree: ed1f5b66348c55b97c2d6fa2300345060883dc96
- Published cleanup blocker: ffaff51e2f05d2b91d0328c843f24b818abbdbaf
- FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
- Repository-rules SHA-256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
- Executor and environment: codex, owner-selected gpt-6.2-sol, enabled Windows Administrator, Rust and Cargo 1.98.0 on x86_64-pc-windows-msvc.

## Acceptance

- AC-01 and AC-02 passed with the five real loopback tests from
  `cargo test --locked --offline -p fdemailclassifier-server -- --test-threads=1`. The fixture set verifies health, version, the served
  OpenAPI and v1 result schema, authenticated single and ordered batch
  results, strict JSON and media types, request and batch caps, validation
  before scheduling, stable errors, full-result suppression on authority
  revocation and valid recovery. The worker fixture uses synthetic messages
  and a fixed SDK worker. It also checks browser-origin and bearer denial,
  rate-limit recovery, disconnected jobs, and standalone metadata and 503
  behavior. The original CLI smoke result remains in
  verification-cleanup-blocker-v2.md; the CLI source is unchanged.
- `cargo test --locked --offline -p fdemailclassifier-core --lib schema::tests` passed four directly affected shared schema tests.
- `rustfmt --check --edition 2024 crates/server/src/lib.rs crates/server/src/main.rs` and `cargo clippy --locked --offline -p fdemailclassifier-server --all-targets --no-deps -- -D warnings` passed. The root lock direct dependency tree resolved
  offline with `cargo tree --locked --offline -p fdemailclassifier-server --depth 1`. The staged record diff passed the whitespace
  check. Canonical native repository validation used an absolute checkout
  root and passed the compatibility boundary for 208 records.
- The package manifests, lock, toolchain, server, core, schemas, API docs
  and license policy matched the tested FDEC-038 published baseline
  3189ccea42d6f92e931170ff3c4759dd03ff1774. Root Cargo.lock SHA-256
  75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182.
  Every registry package record, including registry origin and SHA-256,
  matched the original admitted REST lock. The FDEC-038 lock amendment only
  adds server direct edges to already admitted sha2 0.10.9 and subtle
  2.6.1. The FDEC-328 exact matchit 0.8.4 exception and notices remain in
  effect. The prior license PASS and existing RUSTSEC-2026-0620 finding
  are preserved by reference in the published FDEC-038 local verification.
  Cargo-deny was not rerun. The fresh Dalek build emitted 64-bit and simd
  cfgs without nightly, and the stable target exposed no AVX-512 features.
  This verifies the accepted pinned local configuration.
- FDEC-037 added bounded jobs and aggregate metrics. FDEC-038 added the
  configured bearer, origin policy and shared rate limit. FDEC-039 packaged
  standalone loopback metadata and FDEC-040 added a local example client.
  Neither deployment packaging nor the example changed the tested Rust
  server source or its locked dependency baseline after FDEC-038. Current
  classification requires an admitted host and its configured bearer. No
  live model, email, service credential, non-loopback listener, hosted
  workflow or deployment was used. D006 integration and independent review
  remain separate accepted tasks.

## Cleanup

The owner reported completing the specifically authorized host cleanup.
The Administrator session independently verified the old
C:/GitHub/fdec036-isolated and C:/GitHub/fdec036-tools/rest-candidate.patch
paths were absent. A fresh Git prune dry run listed exclusively the stale
registration of the absent FDEC-036 worktree. Normal Git housekeeping removed
that record, and readback confirmed no stale registration. The previous tool
denial remains in the immutable blocker evidence. The new synthetic test
processes exited, and their managed temporary Cargo directory was verified
absent before closure. The isolated records checkout had no generated output
and is scheduled for ordinary Git worktree removal after publication readback.
