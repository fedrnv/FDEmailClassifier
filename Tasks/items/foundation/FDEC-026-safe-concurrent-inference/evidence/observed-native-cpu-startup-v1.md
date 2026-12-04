# Synthetic observed components to selected CPU runtime

Published execution base `436d697`. Developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Only public test signing keys, a fixed synthetic message and a random-weight
technical GGUF were used. This does not admit a model, establish rights or
activate FDFiles.

A test-only bridge takes the FDEC-025 crate-private `PreparedNative` value from
one signed synthetic candidate and builds private test admission structures
from its exact protected model leases, parsed prompts, security heads,
calibrations and `SelectedExecutionBinding`. On Linux it retains the same
sealed file descriptor and its lease; on Windows it retains the exclusive
snapshot and duplicated handle. The actual selected CPU runtime starts, the
source candidate is dropped, and the test checks that all three protected
leases remain live until shutdown, after which registry reservations and global
CPU session permits return to zero. A synthetic special-token input produced
`ClassificationFailed`; this is a safe refusal, not independent proof of a
particular guard as the cause. The test deliberately constructs private
admission values inside `#[cfg(test)]` and does not add a public constructor.

The model is 15,676,512 bytes, SHA-256
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
its size and digest are verified before use. The fixture generator accepts
only that specific technical file, binds its digest and size to all three
roles in a newly signed synthetic manifest/grant, and leaves its existing
default fixture unchanged. One model used for all three roles does not prove
correct permutation of different real weights; separate FDEC-025 tests use
distinct synthetic bytes for role checks. Random output cannot establish
classification quality, numerical tolerances or actual-model compatibility.

## Verification

- Windows CPU, Rust 1.98, pinned clean llama.cpp
  `29b52d398b294509746ec0a3f28948a3107c0213`: `cargo test --locked -p
  fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed with the synthetic observed fixture. It was rerun
  after adding the explicit global-permit assertion and passed again.
- Linux on the authorized VPS: the same exact isolated technical test passed
  before and after the permit assertion. The final new test and fixture
  generator source SHA-256 matched Windows. The source and synthetic fixture
  exports were hash-checked on transfer. No real mail, trained weights,
  project credentials or CUDA were used.
- Windows selected-runtime regression: `cargo test --locked -p
  fdemailclassifier-core --features llama-cpp runtime::selected::tests --lib`
  passed 14 cases and ignored four explicitly gated fixture cases. The new
  technical case was run separately above. The existing ignored signed-bound
  result case also passed with a newly regenerated default synthetic fixture.
  Generator comparison confirmed six original synthetic vectors unchanged;
  an unidentified two-byte model was rejected before destination creation.
- Windows `cargo clippy --locked -p fdemailclassifier-core --all-targets
  --features llama-cpp -- -D warnings`, formatting and `git diff --check`
  passed after the final test change. An initial build could not find CMake;
  the installed Visual Studio CMake directory was added to PATH before the
  successful run.
- Independent read-only model-session review found and prompted the explicit
  global-permit assertion and identified the limits above. The reviewer did
  not run the Windows or Linux tests.

Git blobs: `runtime/selected/tests.rs`
`872aec82b9e8bc08cd2aa02446be146448952671`;
`runtime/selected/tests/observed_native.rs`
`ab841b210501f84be00b925de8bcaf439eb9a4d2`;
`tests/prepare_bound_runtime_fixture.py`
`c32e4589990274fe11e16d98864af8d4e7fecf51`.
Synthetic exports and build caches remain for audit. Previously denied cleanup
targets were not touched. Real authority, model component admission, runtime
qualification on trained weights and production mailbox integration remain
open.
