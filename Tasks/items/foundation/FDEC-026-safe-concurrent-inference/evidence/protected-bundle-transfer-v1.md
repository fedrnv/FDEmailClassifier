# Protected selected-bundle transfer and worker lifetime

Published execution base: `c27ed22`. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Only fixed public synthetic signing records, synthetic inputs and a random
technical model were used. This does not issue model admission or authorize
trained weights, real mail, live activation or release.

The selected worker now retains an optional preparation slot as its last
field, so the slot remains held while native models and parsed components are
destroyed. Startup moves the complete admitted bundle into one loading
function; fallible model loads unwind while the bundle and its slot remain
owned together. Platform-specific slot fields are gated to Windows and Linux.
The existing opaque preliminary bundle has a consuming transfer available
only to Rust unit tests; no public constructor of an admitted model is added.

The technical test starts the actual CPU worker from that opaque synthetic
bundle and checks the preparation slot remains exclusive through its lifetime,
that protected leases release after shutdown, and that a rejected language
mismatch does not retain the slot. A separately blocked synthetic model
destructor proves the slot remains held during worker teardown, before the
last component finishes. This is a technical test of retained resources, not
an inference-quality or model-rights decision.

## Verification

- Windows CPU: `cargo test --locked -p fdemailclassifier-core --features
  llama-cpp signed_snapshot_components_start_selected_cpu_runtime --
  --ignored --test-threads=1`: **1 passed** on the fixed random technical
  GGUF SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
- Linux on the authorized VPS: the same CPU test **1 passed** with the same
  fixture. The source export SHA-256 was
  `eec050fcd3fa8a8886bb4ec25cd77605e4c3d5efcb45e94083242e40656d7ea1`;
  its seven changed source files matched the Windows byte hashes. The export
  and existing public synthetic fixtures were retained for audit.
- Windows: `cargo test --locked -p fdemailclassifier-core
  models::selected::tests --lib`: **16 passed, 2 ignored**; the ignored tests
  require original private artifacts and were not part of this software check.
- Windows: `cargo test --locked -p fdemailclassifier-core
  runtime::selected::tests --lib`: **14 passed, 1 ignored**. The ignored
  fixture test was not used for this result.
- `cargo test --locked -p fdemailclassifier-core --doc`: **14 passed**,
  including compile-fail checks that preliminary data cannot be used as an
  admitted bundle. `cargo clippy --locked -p fdemailclassifier-core
  --all-targets --features synthetic-fixtures -- -D warnings`, `cargo fmt
  --all -- --check` and `git diff --check` passed.
- `cargo check --locked -p fdemailclassifier-core --target
  aarch64-linux-android`: passed. This checks an unsupported target's build;
  it is not an Android runtime or macOS test.

An independent reviewer identified a Windows drop-order problem, a possible
fork hazard in an earlier version, a platform cfg regression and a separate
prompt lifetime issue on early startup failure. The implementation was
corrected; the reviewer found no remaining concrete blocking issue and did not
run the tests independently. No claim is made that the test-only transfer is
fork-safe, or that partial failure of the second or third native load, startup
timeout, or active native cancellation has been directly exercised by this
test. Those remain qualification work for any future admission bridge.
