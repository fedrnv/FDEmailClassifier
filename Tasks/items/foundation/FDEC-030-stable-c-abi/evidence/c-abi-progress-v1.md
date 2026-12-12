# C ABI v1 software result

Task: FDEC-030. Published claim/source base: 9af9328d51c9338b2b4f93e454956fd80dc9ccce.
Source/rule identities: `c-abi-source-v1.json` (canonical LF SHA256).

The C ABI now consumes a host-controlled selected runtime through the Rust
`register_runtime` bridge. It exports versioned C symbols with fixed-width opaque
resource handles, static errors, decoded/MIME submission, bounded wait,
concurrent cancellation/free, JSON length/copy and explicit resource release.
The header is generated from Rust export signatures/constants by the committed
Rust generator; unsupported export types and unversioned names are rejected.
There are no borrowed allocator-owned result pointers across the C boundary.

The registry bounds 4 sessions, 128 requests and 128 results, never reuses IDs,
rejects wrong/stale handles, reserves result capacity before consuming a request,
and checks process identity before registry locks. JSON remains advisory; the
host retains production admission and publication authority. `synthetic-fixtures`
is opt-in and accepts only its fixed normalized subject/body. Normal builds omit
its constructor. No path/key constructor was added as a substitute for admission.

## Verification

- `cargo check -p fdemailclassifier-ffi`: PASS. Cargo added only the FFI package's reference to the already pinned `serde_json` dependency; no dependency version changed.
- `cargo test --locked -p fdemailclassifier-ffi --features synthetic-fixtures -- --test-threads=1`: PASS: 6 ABI unit/contract tests, 1 generator negative test, 1 public host-bridge doctest. Covers selected fields/MIME results, invalid input/limits/pointers, wrong/stale/double-free handles, repeated waits, unchanged short buffers, exact JSON parsed through the core schema, free during wait, result-quota recovery, nonreuse/overflow, simulated inherited process identity before a held registry lock, and caught panic status. Registry-owned entries return to zero in fixture scenarios.
- `cargo test --locked -p fdemailclassifier-ffi --no-default-features -- --test-threads=1`: PASS: 3 default-boundary tests, 1 generator negative test, 1 doctest.
- `powershell -NoProfile -File examples/c/verify.ps1`: PASS. The script checks the exact generated header, builds the fixture DLL, compiles C11 with Clang `-Wall -Wextra -Werror`, runs result/MIME/negative/ownership, cancellation and 128-request quota scenarios in separate fresh processes, rebuilds the default DLL, compiles/runs its C consumer, and checks through `GetProcAddress` that the fixture constructor is absent. All four C consumer scenarios passed. The final default DLL remains in the shared build cache.
- `cargo clippy --locked -p fdemailclassifier-ffi --features synthetic-fixtures --all-targets -- -D warnings -A clippy::infallible_destructuring_match`: PASS. The only invocation-level allowance is the pre-existing Windows conditional match lint in unchanged core `runtime/selected.rs`, documented by the prior SDK checkpoint. No repository lint policy was changed.
- `cargo fmt -p fdemailclassifier-ffi -- --check`: PASS.
- `git diff --check`: PASS.

## Corrected observations

The first C consumer attempted to start a second fixture immediately after
freeing the first. Its creation was resource-rejected while the prior native
worker still held its reservation during asynchronous teardown. The harness now
uses one fresh process per scenario, and the asynchronous destruction contract
is documented; no resource budget was weakened and no unchanged failed scenario
was retried. The first strict Clippy run identified nested cleanup `if` statements
in the new code; they were corrected and the affected checks passed.

## Acceptance limits and continuation

AC-01/02 software checks pass on Windows x86_64 MSVC/Clang, with fixed synthetic
messages only. The process guard test simulates an inherited identity under a
held lock; no actual Linux fork/platform result is claimed. No trained weights,
model rights, real-mail use, CUDA, external deployment or release were performed.
A standalone C model-package admission entry point still depends on the genuine
shared admission prerequisites; this bridge does not fabricate that authority.
D004 is open, so this is not formal FDEC-030 or D005 closure and emits no version
request. Author diff inspection is not an independent Epic review.

The necessary one-line root `Cargo.lock` dependency edge accompanies the scoped
FFI package change and reuses the already pinned serializer for the shared JSON
contract. No unrelated source, accepted task, private artifact or denied cleanup
target was changed. Existing `.idea/` and the untracked FDEC-282 script remain
untouched. Ignored build artifacts are retained for reuse.

Fresh-turn next action: fetch current published state, read governing rules and
FDEC-031's immutable scope/ACs, then claim and implement its C++17 RAII wrapper
over this actual C ABI under the published owner-directed SDK continuation.
Preserve the model-admission and FDFiles persistence boundary; continue toward
library prerequisites and FDS-844/845. The Codex Goal remains active.
