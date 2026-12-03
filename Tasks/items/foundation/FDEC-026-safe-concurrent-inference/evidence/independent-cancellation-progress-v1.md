# FDEC-026 independent cancellation progress

Published source baseline `57a99f043b2be92c9e8dafa4650b1c77001c9272`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The reviewed candidate adds a shareable selected-request cancellation handle
and its tests. Canonical LF SHA-256 identities:

- `crates/core/src/runtime/selected.rs`: `465759d80062242072ebbc04c9c1b1cf0d753b4b50ce1fabdb8a9fcb9eec730e`
- `crates/core/src/runtime/selected/tests.rs`: `618607f426fff899f058e75be5126a803c640576745c8184595972a561f54b7e`

Verification on Windows, Rust 1.98.0, synthetic in-memory providers and messages:

- `cargo test -p fdemailclassifier-core runtime::selected::tests --lib`:
  PASS, 8 tests. Active and queued waiters reject cancellation; other requests
  succeed. Cloning, dropping and using a stale handle cannot cancel another
  request. The waiter tests synchronize before cancellation. Existing selected
  route isolation, bounded queue, deadlines and failures remain covered.
- `cargo test -p fdemailclassifier-core --doc runtime::selected::SelectedRequest::cancellation_handle`:
  PASS, one public API compile example; no model executed.
- `cargo clippy -p fdemailclassifier-core --lib -- -D warnings`: PASS.
- `cargo fmt --all -- --check`: PASS after correcting formatting-only findings
  in two earlier attempts; `git diff --check`: PASS.

The handle contains only the existing per-request control signal. Cancellation
is idempotent and a result already returned cannot be retracted. Dropping a
handle does not cancel the request. No admitted-bundle constructor, new model
authority, mailbox operation, private input, actual weights or CUDA was used.
The existing local Rust build cache was reused; no disposable model artifact was
created. FDEC-026 is not closed: actual-model admission, D003 and the accepted
release and integration gates remain open.

Next in a fresh task-scoped turn: fetch and resume the published FDEC-032 owner
claim; expose the new handle through the supported Python interface and verify
cross-thread per-request cancellation with synthetic fixtures, while retaining
session close and privacy-safe errors. Existing Python build environment and
local caches are available. Do not use any path whose cleanup was rejected by
policy. No real mail, trained weights, deployment or release is authorized.
