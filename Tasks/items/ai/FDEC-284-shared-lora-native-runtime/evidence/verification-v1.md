# FDEC-284 internal shared LoRA backend verification

## Result and boundary

The opt-in Linux CPU feature `llama-cpp-shared-lora` builds a crate-private
native owner for one sealed base and independent contexts for any nonempty
subset of two LoRA roles and the unadapted security role. Adapters use fixed
scale 1.0. Role contexts share one native base and retain every sealed input
lease until the last native context, adapters and base have been released.
Construction is transactional, rejects unsupported devices, duplicate or
unsealed inputs and checks cancellation between potentially long native steps.
The backend is not interruptible during an individual upstream load call.

The `SharedModels` owner is neither Send nor Sync and intentionally exposes
no role handles to production callers. It is not connected to the selected
worker, Python API or host admission. Adapted contexts have no qualified
general or security span capability; the unadapted security role retains a
security guard only for a separately qualified base identity. On a forked
child the wrapper leaves inherited native objects and their leases for process
exit instead of touching possibly inherited locks. Signed role binding,
resource budgeting, actual-use authority and a guarded worker-facing interface
remain later work. No real mail, trained weights, CUDA, pruning, production
deployment or FDFiles integration was used here.

## Verification

All Linux tests ran locally on the owner-authorized CPU VPS, under isolated
systemd units with zero swap, restricted networking and bounded CPU, memory
and runtime. The source archive was taken from published claim `f556c82` and
the seven changed overlay files below were compared byte for byte with the
Windows workspace. The pinned upstream source verifier ran during native
builds. FDTasks developer policy is 5.7; native admission remains qualified
at its actual 5.6 boundary.

| Check | Result |
| --- | --- |
| Linux `cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures --lib shared_ -- --ignored --test-threads=1` | PASS, 5 tests with the random GGUF and two deterministic nonzero technical adapters. All seven role subsets, A/B interleaving and distinct effects, unadapted security, guard denial, marker rejection, sealed leases, duplicate and invalid inputs, cancellation, limits, drop ordering and forked-child drop were exercised. The long-input test ran with `llama-cpp-small-ubatch` and checked noncausal fallback. |
| Same command without `synthetic-fixtures` | PASS, 4 tests against the non-instrumented shared implementation. |
| Synthetic-only partial-initialization test | PASS at ten cancellation checkpoints: no published handles, no retained file descriptors, and zero remaining counted FDEC owners, bases, adapters and role contexts. Counters do not instrument every allocation internal to llama.cpp or temporary fallback context. |
| `shared_owner_is_not_send_or_sync` | PASS, compile-time ambiguity checks establish both negative auto-trait properties for the internal owner. |
| Existing `microbatch_boundaries_preserve_technical_features_and_generation` on the same shared/AVX2/small-microbatch build | PASS against the existing independent technical reference for 512, 513, 600 and 700 token inputs, including feature tolerance, generation, context limit and cancellation. |
| Linux portable `llama-cpp` build with shared feature OFF | PASS: five focused existing native tests for loading/generation, independent security features, long boundaries, noncausal input and selected tokenizer guard. |
| Windows `cargo test --offline --locked -p fdemailclassifier-core configuration_rejects --lib` | PASS, existing default/no-native configuration. The new feature is Linux-only; a Windows shared backend was not tested or provided. |
| `cargo fmt --all -- --check` and `git diff --check` | PASS. |

The Python binding was built locally on Linux from `bindings/python` with
`cargo build --offline --locked --release --features native-cpu,fdemailclassifier-core/llama-cpp-shared-lora`.
Its CMake cache recorded shared support ON and synthetic counters OFF.
`readelf -Ws` confirmed the compiled shared native functions are hidden, while
`nm -D --defined-only` and an import on the matching CPython 3.13 environment
found no shared or synthetic public entry points. The existing module entry
point remained available. This is a build/export check, not a Python API for
the shared backend.

The independent reviewer inspected native and Rust ownership, partial failure,
fork behavior and the feature boundary in the same workspace and host. Their
findings led to the positive adapter-effect test, ten-checkpoint cancellation
instrumentation, guard negatives, and the long-input reference comparison.
This is an engineering review, not an external organization or legal opinion.
Detailed logs and the temporary source/build tree remain in the protected VPS
workspace; no additional copy of the technical model was stored on Windows.

## LF-normalized changed-source SHA-256

- `crates/core/Cargo.toml`: `809db003f0a95386b500d44228306d654d6510700365ccd150f61ec7ae2bd666`
- `crates/core/build.rs`: `81434105c76805aae88269ca6c9b451ce33aa1da30649eaddca417d1887ce4f6`
- `crates/core/src/inference/README.md`: `e559f7e7abef84df13fa96817694695cca7bf1d05c8e4e9ae4aebb7967e119c5`
- `crates/core/src/inference/native.rs`: `3a9fa4ab23ff87db6e1cd7ebac087a339a9afc5ddd5720d5551a84e1cbbf26b0`
- `crates/core/src/inference/native/CMakeLists.txt`: `ec676e2033f35d47cafd11cb405de0d15ff2ea680dcd2db77dd8bdbf05252892`
- `crates/core/src/inference/native/shim.cpp`: `e4676b8372238abc7a9ad51afeed8dd0fade66ea8ce47bd4d96665f47f44c54f`
- `crates/core/src/inference/native/shared_tests.rs`: `33e4107398bd8ccbc4b918920e16ec196cae3c513e3180bcab1ed2350e2e3507`

The FDEC-283 diagnostic's memory and output observations do not automatically
apply to this internal implementation. The user-facing runtime and its budget
still use the existing separate-model path until a later authenticated binding
and integration are implemented and verified.
