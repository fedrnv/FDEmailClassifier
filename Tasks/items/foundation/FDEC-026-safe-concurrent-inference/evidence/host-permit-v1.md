# Retain a host quota through selected-worker teardown

Execution baseline: `453b735`. A private `RetainedWorkerOwner` couples the
rechecked transfer to a host-supplied lifetime guard. The worker keeps it
through startup and processing. The native models are destroyed first, then
the transfer and its protected slot, then the guard. Early invalid-device and
partial-budget failures release the transfer before the guard; a startup
caller timeout does not release either while the worker is still loading.
The internal `start_rechecked` binds the resulting request identity to the
same retained transfer. It has no production call site or public constructor.

The guard is a generic Rust lifetime token, not proof of admission, current
status, rights, matching candidate identity or a process-wide quota. A future
trusted binding must supply the actual candidate-specific permit and maintain
its same-process origin; it must not use a guard whose destructor requires the
Python GIL, calls user code or blocks indefinitely. The host still needs
independent trusted inputs and current-status/rollback checks at use and
publication. Neither this change nor a synthetic signature permits real use.

## Verification

- Windows x86-64 and Linux VPS: the exact native CPU test
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed with a fixed random technical GGUF and public
  synthetic signatures. It observes guard release after snapshot teardown for
  normal runtime shutdown, injected failures after loading preceding native
  models, a worker panic with unwinding, invalid device/partial budget
  rejection, and timeout barriers after the first or second native load.
  During timeouts, the guard, slot, leases and three CPU reservations stay held;
  the test releases the barrier and checks cleanup and retry. The native call
  itself is not interrupted.
- An isolated subprocess simulates a transfer with a foreign origin PID and
  checks that the guard is not dropped. Parent requires an explicit child marker
  and bounds waiting to 30 seconds; a zero-test child cannot pass. This does not
  perform a real `fork`, exercise inherited locks or qualify raw Rust runtime
  behavior after fork. The owner takes its PID from the transfer and intentionally
  leaves inherited guard/resources for process teardown when origins match.
- The full selected runtime suite passed 15 tests, one fixture ignored; doc
  tests passed 14. Windows clippy with synthetic fixtures and warnings denied,
  formatting and `git diff --check` passed.
- Linux source archive SHA-256
  `dd13b0972eda4bbba64d0a285adea4395f2fcbabc1d17e2e0bd5b00c8b9185e9`.
  After extraction, the three edited files were touched so cargo rebuilt the
  exact candidate; the earlier v2 run reused an old binary due to archive file
  timestamps and is not counted as evidence for v2. The technical GGUF SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`,
  llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`.
- An initial clippy run rejected a collapsible conditional; the code was fixed
  and clippy passed. An independent agent identified a foreign-origin PID bug
  and a potential zero-test subprocess false positive; both were corrected and
  rechecked. The agent did not run the tests. No trained weights, real mail,
  CUDA, activation or model rights determination was involved.

Normalized source SHA-256 values:

- `crates/core/src/models/selected/manifest/native_preparation.rs`: `19dcb8df872ca161cb0f0b541cff9217e31517da24e9c6508cc1eb2d58e99bac`
- `crates/core/src/runtime/selected.rs`: `db70c77daa3cda55bb1b6400cb58e73c8d10ed4a950fd36a970230cc527ac27e`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `82d708bb230e64d4f72bf029b9f519d02e6f3f1c0fec10a31f6745fa1beb69d3`

This does not complete the Python bridge, actual model admission, FDFiles
integration or release. A hung native loader, panic=abort, process termination,
foreign-origin guards paired incorrectly by the trusted caller, and raw runtime
fork behavior remain outside the observed guarantees.
- A supplementary clippy invocation with both `llama-cpp` and
  `synthetic-fixtures` was interrupted after a long native C++ build and has
  no pass result. Its cargo, CMake and compiler processes were no longer
  present after interruption. The focused native tests and the regular clippy
  invocation above completed independently.
