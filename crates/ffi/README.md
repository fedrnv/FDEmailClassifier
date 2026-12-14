# C ABI v1

This crate produces a C-callable shared/static library and an rlib for a Rust
embedding host. Declarations are generated in `include/fdemailclassifier.h` from
the exported Rust signatures and status constants. Regenerate and check locally:

```text
cargo run --locked -p fdemailclassifier-ffi --bin generate-header
cargo run --locked -p fdemailclassifier-ffi --bin generate-header -- --check
cargo build --locked -p fdemailclassifier-ffi --lib
```

The generator supports this intentionally small scalar/pointer ABI and rejects
unknown types and unversioned exports. No external header generator is required.
ABI v1 uses fixed 64-bit resource handles and signed 32-bit status values;
`size_t` matches the caller's architecture. Compile consumers for the library's
target. The generated header supports C11/C++17; define `FDEC_STATIC` when linking
the static library on Windows. The default Windows build produces
`target/debug/fdemailclassifier_ffi.dll` and `.dll.lib`.

## Session creation and model authority

A Rust host transfers an existing selected runtime with
`fdemailclassifier_ffi::register_runtime(runtime)`. It gives the returned session
handle to its C consumer. The runtime can originate from the existing independently
admitted bundle or host-controlled preparation path. Its native snapshots, status
guards, limits, deadlines, role profile and ownership remain attached to it. This
bridge does not grant model use rights, establish trusted issuers, admit arbitrary
paths or qualify private weights. There is deliberately no C path/key constructor
that pretends to establish the unresolved production admission prerequisites.

```no_run
use fdemailclassifier_core::runtime::selected::SelectedRuntime;
use fdemailclassifier_ffi::{FdecHandle, FdecStatus, register_runtime};

fn transfer_to_c(runtime: SelectedRuntime) -> Result<FdecHandle, FdecStatus> {
    register_runtime(runtime)
}
```

The host bridge requires a `SelectedRuntime`; a model path cannot be passed in
its place.

```compile_fail,E0308
use fdemailclassifier_ffi::register_runtime;

register_runtime(std::path::Path::new("model.gguf"));
```

D004 completed its synthetic software scope. Production model admission and
real-mail classification still require separate authority and evidence.

## Ownership and calls

Treat every nonzero `FdecHandle` as opaque. Handles are typed internally, never
reused within the process, and not pointers, credentials or use grants. The
process-wide registry permits at most 4 sessions, 128 requests and 128 results.
The worker's separate queue, CPU-thread, startup and request limits still apply.
Errors use fixed status values and static descriptions: `status_message` returns
a borrowed UTF-8/NUL-terminated pointer valid for the library's lifetime; do not
free it. No status contains message content or a model path.

1. `submit_fields` takes UTF-8 subject/body slices, format 0 (plain) or 1 (HTML),
   and 1–3 attempts. `submit_mime` instead normalizes bounded MIME bytes.
   Combined raw input is at most 2,000,000 bytes; normalized input must fit the
   selected worker's existing 16 KiB/nontruncation boundary. Attachments are excluded.
2. `request_wait` consumes the response once and returns a result handle with
   strict schema-v1 JSON. A result slot is reserved before consuming the response;
   quota failure leaves the response available for a later wait. Other errors
   after consumption require a new request. Repeated wait returns `CONSUMED`.
3. Use `result_size`, then `result_copy_json` into a caller-owned buffer. The bytes
   have no appended NUL. Add one in your own storage when using C string functions.
   The library owns its result allocation until `handle_free`; no Rust allocator
   pointer crosses the boundary. A short buffer is unchanged and returns the
   required byte count with `BUFFER_TOO_SMALL`.
4. Call `handle_free` exactly once for each session, request and result, including
   requests already waited or cancelled. Zero is a no-op; stale/wrong-kind handles
   are rejected. Freeing a request cancels it. Freeing the session closes its
   worker after already-started submit calls release their temporary references;
   keep sessions alive until outstanding requests complete.

Worker destruction is asynchronous. Creating another worker immediately after
freeing its predecessor can still return `RESOURCE_LIMIT` until native teardown
releases the prior reservation; freeing a handle does not bypass that budget.

Pointer-bearing functions require valid readable/writable, aligned and disjoint
storage for the documented duration. Null input is permitted only with zero
length. Output pointers must always be nonnull. Errors zero outputs, except the
required length on `BUFFER_TOO_SMALL`. These checks cannot validate arbitrary
dangling pointers or prevent caller data races. Callers must uphold the C memory
contract. Rust panics are caught at status-returning exports and become `PANIC`;
process aborts, allocation failure and invalid caller memory are not recoverable
status errors. The boundary never logs raw email.

## Concurrency and persistence

Different handles may be used concurrently. One wait consumes a request; another
concurrent wait returns `CONSUMED`. `request_cancel` and `handle_free` can cancel
while a wait runs, without acquiring a lock held by inference. Already-started
operations retain owned references and may complete after a concurrent free;
subsequent calls with that freed handle fail. Copying a result remains safe if
another thread frees its handle, because the call retains the immutable buffer.
Cancellation cannot retract a returned result. The API rejects inherited session
state after process fork before touching its global locks; create a fresh process
instead of reusing inherited handles.

Returned JSON is advisory metadata, not permission to move/delete/reply to mail
or publish a category. FDFiles must separately enforce request receipts, exact
input/account/settings revisions and current status/rights at its transaction
boundary. Use the existing Rust/Python host-bound result path for that operation;
this JSON copy API does not export a publication grant.

## Local contract verification

```text
cargo test --locked -p fdemailclassifier-ffi --features synthetic-fixtures -- --test-threads=1
powershell -NoProfile -File examples/c/verify.ps1
```

The Windows verification script compiles and runs a real C11 DLL consumer, then
rebuilds the normal library and verifies that the fixture constructor is absent.
It requires local Clang and an MSVC/Windows SDK installation. It runs locally,
never in a hosted workflow. Build artifacts remain in the ignored target cache.

The opt-in `synthetic-fixtures` feature exports `fdec_test_v1_session_create`.
Its declarations require `FDEC_ENABLE_SYNTHETIC_FIXTURES` in C; it only accepts the
fixed subject `Synthetic subject` and body `Synthetic body` after normalization.
It neither accepts arbitrary messages for fake classification nor loads trained
weights. Normal builds omit this constructor. Backend features `llama-cpp` and
`llama-vulkan` forward to the core; Vulkan and actual model use need their own
qualified environments and admission evidence.
