# FDEC-029 Rust SDK verification

Publication base: 9e97ad23564119a1f52f2faab80fb52abb483cce. Tested source tree before task metadata: 819e1d0ef465c73718d38e4aaac8086f739e90d7.
Manual FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.

## AC-01 and AC-02 results

- `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures sdk_v1 -- --test-threads=1` passed (4 tests, 128 unrelated unit tests filtered out). Sync and await give identical advisory values. One active worker request and one queued request return explicit cancellation after a third request is rejected with Busy. The future wakes on cancellation, drop cancels the waiter, and the bounded waiter counter rejects exhaustion and releases capacity. Invalid configuration and unbound result publication return typed errors.
- `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures runtime::selected::synthetic::tests::fixture_runs_the_selected_route_and_cancels -- --exact --test-threads=1` passed (1 test). The fixed fixture observes the worker's fixture permits return to zero after shutdown before starting and cancelling a second worker request.
- `cargo test --locked -p fdemailclassifier-core --doc` passed (2 compile tests and 14 compile-fail tests). The SDK rejects a filesystem path as a substitute for a host-transferred runtime. Admission and result-provenance types remain protected.
- `cargo run --locked -p fdemailclassifier-example` passed against the public workspace crate. The external example compiles typed synchronous and asynchronous clients and the consuming host-runtime constructor. Execution only prepares a fixed synthetic message and bounded configuration.
- `cargo fmt --all -- --check` and `git diff --cached --check` passed.
- `cargo clippy --locked -p fdemailclassifier-core -p fdemailclassifier-example --features fdemailclassifier-core/synthetic-fixtures --all-targets -- -D warnings -A clippy::infallible_destructuring_match` passed. The one invocation-level allowance is for the unchanged Windows-only lint recorded in the software checkpoint.

The first candidate's standalone queue test passed but its additional fixture worker occupied the shared synthetic quota while its dedicated thread shut down. The subsequent unbound-result test encountered ResourceLimit on fixture startup. The final candidate exercises queue pressure in the existing cancellation test using one worker and observes both accepted requests complete with Cancelled. The dedicated synthetic lifecycle check separately verifies permit release. No runtime resource or scheduling logic changed.

The author inspected the candidate and used Rust and Cargo 1.98.0 on x86_64-pc-windows-msvc with the locked workspace and its opt-in synthetic fixture. The workspace example is a source consumer. This development crate is marked publish = false. Default features were used for docs and the example, and no Linux SDK, product integration, or release acceptance is claimed. Model admission, authorities, real mail and data, CUDA, and publication of packages remain outside this result. The SDK and C ABI signatures are unchanged from the software checkpoint. D005 integration and independent review remain separate tasks.

No disposable worktree or private artifact was created. Reusable Cargo cache was retained. The existing untracked IDE state, FDEC-282 script, and prior denied cleanup targets were preserved.
