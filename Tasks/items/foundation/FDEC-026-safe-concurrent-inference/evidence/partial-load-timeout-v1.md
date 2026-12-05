# Selected worker partial-load and startup-timeout checks

Published execution baseline: `123d348`. These tests use synthetic signing
records and the fixed random technical GGUF, not the trained classifier,
private mail or an admission grant. No CUDA execution occurs.

The selected worker's existing component-loading sequence now accepts a private
loader function internally; the ordinary path still supplies `inference::load`.
The focused test wraps that exact native loader to count calls, then corrupts
only the synthetic second or third model path (and removes the corresponding
Windows snapshot handle). Both cases return unavailable; the call count proves
that all preceding native loads succeeded and the intended later load was
reached. Protected model leases and CPU reservations are released, and a new
bundle can be prepared. No public admission constructor is added.

For startup timeout a controlled gate pauses the worker immediately before
`load_components` while it owns a protected bundle. After timeout, all three
CPU reservations, model leases and the exclusive preparation slot remain held.
Releasing the gate lets the real CPU loader finish; the abandoned worker then
exits, releases its leases and reservations, and permits fresh preparation.
The gate does not simulate a hang inside the native loader, prove native
preemption or exercise active native cancellation.

## Verification

- Windows x86-64: the actual CPU test
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed, 1 test, 33.24 seconds. The first attempt failed
  before compilation because `FDEC_LLAMA_CPP_DIR` was not set; subsequent
  runs used the pinned clean source checkout and the existing synthetic fixture.
- Authorized Linux VPS: the same CPU test passed, 1 test, 6.09 seconds,
  against the exact two modified source files. The source export SHA-256 was
  `4c266de5fc4ef79fc631f2edf8cd3b4842c1c735de485ef70eb39827b1a62cc0`.
  Offline build used pinned llama.cpp revision
  `29b52d398b294509746ec0a3f28948a3107c0213` and the same technical fixture.
- Windows `cargo test --locked -p fdemailclassifier-core
  runtime::selected::tests --lib` passed 14, with one pre-existing ignored
  fixture test; `cargo clippy --locked -p fdemailclassifier-core --all-targets
  --features synthetic-fixtures -- -D warnings`, `cargo fmt --all -- --check`
  and `git diff --check` passed.
- The technical GGUF SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
  Normalized source SHA-256 values are `ef775f5faedebed132129e233175ed35cbe30b3a0c480b95061d4128ec1730ec`
  for `crates/core/src/runtime/selected.rs` and
  `6cc378be9e2b4808560a81639577342f2768e5f2afeb12b2934b165f88bc08f1`
  for `crates/core/src/runtime/selected/tests/observed_native.rs`.

An independent agent reviewed the diff and found no concrete blocking issue;
it did not run the tests. The ignored native test examines the process-global
budget and was run alone with one test thread; unrelated simultaneous runtime
sessions could make that assertion fail. The timeout evidence does not establish
behavior of a stuck native call. Actual-model rights, admission, live mailbox
integration, FDEC-026 closure and release remain open.
