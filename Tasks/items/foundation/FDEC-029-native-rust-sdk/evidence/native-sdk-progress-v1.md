# Native Rust SDK software result

Task: FDEC-029. Source base: 6517dbcc5974c0bb4e810fc4eb3156b291e5941c. Source and governing rule identities:
`native-sdk-source-v1.json` (canonical LF SHA256 bindings). The bounded task diff
was inspected by its author; this is not an independent Epic review.

Implemented `sdk_v1` over the existing selected runtime: owned classifier,
configuration/result/error aliases, sync requests, `.await`, explicit async
conversion, cancellation on drop, bounded waiter allocation, and bound-result
access. The helper waiters have a process-wide maximum of 32. The original model
admission and host persistence boundary is unchanged. The example uses fixed
synthetic input, compiles sync/async callers, and does not run inference.

## Verification

- `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures sdk_v1 -- --test-threads=1`: PASS, 4 tests. Sync/await equivalence, executor wake on cancellation, drop cancellation observed at the waiter, waiter quota accounting, invalid settings/limits/profile and unbound-result rejection. Final run: 4 passed, 0 failed, 127 unrelated unit tests filtered out; no unrelated suite claimed.
- `cargo test --locked -p fdemailclassifier-core --doc`: PASS, 2 executable compile examples and 13 compile-fail privacy/admission contracts.
- `cargo run --locked -p fdemailclassifier-example`: PASS; bounded synthetic input/configuration sample, no model loaded.
- `cargo clippy --locked -p fdemailclassifier-core -p fdemailclassifier-example --features fdemailclassifier-core/synthetic-fixtures --all-targets -- -D warnings`: FAIL on an existing `clippy::infallible_destructuring_match` at unchanged `runtime/selected.rs:1051`. This conditional match also handles Linux-only command variants; it is outside this task's changed scope.
- Same focused clippy command with `-- -D warnings -A clippy::infallible_destructuring_match`: PASS. Only that existing platform-specific lint was allowed for this invocation; no repository lint policy was changed.
- `cargo fmt --all -- --check`: PASS after formatting; the initial formatting check reported the new unformatted code and was corrected before the final check.
- `git diff --check`: PASS.

The full `Get-SourceState` scan was cancelled before completion to avoid turning a
manual software result into a repeated whole-repository admission scan. No native
admission PASS is claimed. The exact changed-file/rule/parent-state identities
are recorded above for the supported manual developer route.

## Limits and continuation

Windows-only acceptance for this SDK candidate; no Linux SDK result is claimed.
Only fixed synthetic messages were used. No trained-model rights, real-mail use,
production model admission, category publication, CUDA, deployment or release was
performed. D003/D004 remain open, so this is a software checkpoint, not task or
Epic closure. No version request is emitted for incomplete formal closure.

Existing unrelated `.idea/`, FDEC-282's untracked `scripts/full_case.py`, and the
FDFiles working-tree changes were preserved. Build cache retained; no private
artifacts or previously denied cleanup targets were removed.

Fresh-turn next action: fetch both repositories, read current rules and task
state, and claim dependency-independent FDEC-030 stable C ABI under the published
owner-directed software continuation. Read its immutable scope/ACs before editing.
Then continue the C++ wrapper, library prerequisites and FDS-844/845 integration.
Return to FDEC-029 closure after D004 and its current acceptance prerequisites
are satisfied. Codex Goal remains active; no user input is required for the next
independent software task.
