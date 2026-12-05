# Bounded startup duration for the selected runtime

At published implementation base `255b80d820dcb32571437643145cc22466319358`,
FDEC-265 had twice reached the previous 60-second `Limits::new` startup maximum
before all three selected CPU models loaded; neither attempt submitted a
classification. The owned runtime now accepts an explicitly requested startup
duration up to 300 seconds. Zero and values greater than 300 seconds remain
invalid. The request-duration maximum, queue and thread bounds, callers'
defaults and the actual timeout/late-worker ownership mechanisms are unchanged.
This changes an accepted argument range; it does not promise that any model
will load within the new ceiling or interrupt a native operation in progress.

On Windows Rust 1.98.0, `cargo test -p fdemailclassifier-core runtime:: --lib`
passed 25 tests with one fixture-dependent test explicitly ignored. New
constructor checks cover one nanosecond, 60, 61 and 300 seconds, zero and 300
seconds plus one nanosecond; a request timeout above 300 seconds still fails.
Existing slow-start and selected partial-start tests passed and continue to
verify timeout signaling and retention of reservations until the worker exits.
`cargo test -p fdemailclassifier-core --lib` passed 106 tests with four
explicitly ignored tests requiring separate protected or synthetic fixtures.
`cargo fmt --all -- --check` and `git diff --check` passed.

The first runtime suite exposed a pre-existing, reproducible failure in its
`Observed` test model: it had not opted into the new fail-closed untrusted-span
guard. The test-only model now invokes the existing synthetic span guard; its
negative marker assertion remains, and the final suite passed. No production
guard was relaxed. An independent agent reviewed both the timeout change and
the fixture correction but did not run the tests independently.

The Python binding passes this value directly to the Rust constructor and keeps
its 60-second default. Its existing negative test still expects 61 seconds to
fail and must be updated under the separate FDEC-032 software scope before the
rebuilt Python suite is considered current. FDFiles currently uses the default
and needs its own bounded configuration work if a longer start is required.
No Python wheel was rebuilt or tested in this work packet. No trained weights,
real messages, CUDA, model admission or release were used or established.

Normalized source SHA-256 identities:

- `crates/core/src/runtime/mod.rs`: `874210518f05a0d54bfd91e45fb5709135d1e75d355f414e6f71d131557a7b5c`
- `crates/core/src/runtime/tests.rs`: `e6bc0386b9ace36ce42e5ebc3c6c24290a7157f9f945d55c9b7a7dfcbc2f01ed`
