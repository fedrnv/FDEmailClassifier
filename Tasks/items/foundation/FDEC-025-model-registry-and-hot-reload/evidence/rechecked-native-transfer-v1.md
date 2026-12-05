# Rechecked protected native transfer

Execution baseline: `943d2f4`. The existing opaque preliminary bundle has a
crate-private, consuming transition into a PID-guarded retained transfer.
Before moving ownership it rechecks the signed v2 inputs against the same
retained candidate, derives all execution identities from that observation and
compares them to the original protected bundle binding. The transfer retains the
candidate, all native snapshots and exclusive preparation slot. It records
status digest, revision, validity windows and check time from that same check.
It does not expose protected components or construct an admitted runtime.

A subsequent check derives a new observation from the same retained candidate.
A failed check invalidates the previously retained observation; a later valid
check can replace it. The original slot and its snapshots remain held until the
transfer is dropped. A foreign-process drop deliberately forgets inherited
state, consistent with the preliminary bundle's process boundary. Fork after
transfer has not been exercised and must not be claimed as qualified.

The caller still supplies issuer, status pointer, revision floor, clock and
limits. This transition cannot establish that they are trusted, prove rights or
current external status, prevent rollback when a caller supplies stale trusted
context, or fence a later use/publication. These duties remain with the host and
journal. The object can become stale immediately after a successful check and
there is no production consumer or model-admission interface in this change.

## Verification

- Windows: `cargo test --locked -p fdemailclassifier-core
  models::selected::tests --lib` passed 17 tests, with 2 pre-existing private
  original-artifact tests ignored. The new focused test rejects another valid
  self-signed issuer and another valid grant, v1, mismatched model/installation,
  expired or revoked status, wrong floor and bad signature. It checks slot and
  budget recovery, newer valid status, failed-refresh invalidation, retained
  candidate and release of its resources.
- Windows: `cargo test --locked -p fdemailclassifier-core --doc` passed 14
  checks, including compile-fail API boundaries; `cargo clippy --locked -p
  fdemailclassifier-core --all-targets --features synthetic-fixtures -- -D
  warnings`, `cargo fmt --all -- --check` and `git diff --check` passed.
- Authorized Linux VPS: the same selected-model unit suite passed 17 tests,
  with 2 pre-existing private-artifact tests ignored. The source export SHA-256
  was `911bf6eef1ee757d576974774d9f83428de07d14c7caab84a4dde334e158de12`;
  its modified files had normalized SHA-256 values
  `9943ac0f800830d64e6b662b16947f86f28314626c481aa3ba5680d6f3e5d3df`
  (`native_preparation.rs`),
  `898078315d9b9caa2d54f038f9425e66d1d25429c55b86d9c5793839c345fec3`
  (`models/selected/tests.rs`) and
  `c2eed464b2205352a21a0f0f69914905371731750b94f77cf388fa9ecad54061`
  (`runtime/selected.rs`).
- Initial Windows compilation failed because a test used `assert_eq!` with a
  deliberately non-Debug digest. The test was corrected and the affected
  suite rerun successfully; no model data was exposed.
- An independent reviewer identified stale-observation and post-extraction
  fork risks. The implementation now invalidates failed refreshes and retains
  the inner bundle in the guarded wrapper; final review found no other concrete
  blocking issue. The reviewer did not execute the tests.

Only synthetic inputs and public test keys were used. Actual model admission,
rights, real mailbox processing, FDFiles integration and release remain open.
