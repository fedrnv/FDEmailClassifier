# Cooperative stop between selected model loads

Published execution baseline: `048b3ba`. The selected CPU worker now receives
its startup shutdown signal while loading the three components. It checks the
signal before and after each native load; once observed, the worker stops
loading, drops already opened models and releases protected resources and
reservations when the worker exits. The existing factory-based synthetic path
keeps its prior interface. No public admission constructor was added.

This is cooperative, not hard preemption. A native load already in progress
cannot be interrupted by this change. A short race exists between a signal
check and the following native call, so the change does not guarantee that no
native call can begin after the caller's timeout. Resources remain held until
the actual worker and active native call finish.

## Verification

- Windows: `cargo test --locked -p fdemailclassifier-core
  runtime::selected::tests --lib` passed 15 tests, with one pre-existing ignored
  fixture. A new ordinary test holds the first or second synthetic loader until
  startup returns Timeout, confirms all three reservations remain held, then
  releases the loader and checks that no later call occurred and all created
  models and reservations were released.
- Windows x86-64: the actual native CPU test
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed, 1 test, 61.41 seconds. It holds the first and then
  second real native opens of the fixed random technical GGUF across timeout,
  checks protected-slot exclusivity, retained leases and reservations, confirms
  the number of loader calls, and permits fresh preparation after cleanup.
- Authorized Linux VPS: the same CPU test passed, 1 test, 25.19 seconds.
  The exact source export SHA-256 was
  `d18700f724c84ee4c20548e0f872de2d05dcb42c7e29a18a95af0352ffbe103f`;
  its three modified source files matched the normalized hashes below.
- Windows `cargo clippy --locked -p fdemailclassifier-core --all-targets
  --features synthetic-fixtures -- -D warnings`, `cargo fmt --all -- --check`
  and `git diff --check` passed.
- The technical GGUF SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
  the clean llama.cpp revision is `29b52d398b294509746ec0a3f28948a3107c0213`.
  No trained model, private mail or CUDA execution was used.

Normalized source hashes:

- `crates/core/src/runtime/selected.rs`: `0de63126ee1a7e3af5bf7aa0101eec1d627825065a41c7eea7c3a1db10f957bb`
- `crates/core/src/runtime/selected/tests.rs`: `bab9795cd0074b6fdf434f3d29a11db5cd90d1c3ee7a5c351d241bc509ff5da8`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `9171c900ac062fc6ba9786a265709d4c8642e506a2ab0b26d2c02995dcb52b8e`

An independent agent reviewed the diff and found no further concrete blocking
issue after identifying the check/call race and recommending the ordinary
regression test. The agent did not run the tests. The native integration test
uses the process-global budget and was run alone on one test thread. This
result does not establish behavior of a hung native load, trained-model rights
or admission, FDFiles integration or release.
