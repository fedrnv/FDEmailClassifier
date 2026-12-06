# FDEC-286 verified shared LoRA native bridge

## Result and boundary

The Linux 64-bit opt-in bridge opens FDEC-284's native CPU group only from the
exact sealed base and selected role-specific adapters retained by FDEC-285.
It rechecks the supplied signed-use observation before construction and again
after it, checks the origin PID and cancellation at the native boundary, fixes
adapter scale at 1.0, and retains the exclusive preparation borrow and protected
file leases while native contexts are alive. Failed openings drop native partial
resources. The snapshot budget accounts for retained files, not native context
memory or full process RSS. A one-use internal token with private fields prevents
another safe crate module from constructing native input from arbitrary paths or
role mappings. The native group exposes no production handles or inference;
adapted general and security guards remain unqualified.

This is not model admission, real-mail permission or quality evidence. Reusing
the same caller-supplied signed bytes and timestamp for the second check does
not prove that no newer revocation exists or that the clock, issuer and status
source are trusted. A future host must obtain and verify independently current
inputs at every required use and publication boundary. Cancellation is checked
before and after lengthy calls but is not atomic against a later cancellation;
the upstream individual model load is not interruptible until it returns.
No trained model, private mail, CUDA, pruning, FDFiles integration, deployment
or distribution was used or authorized by this internal bridge.

## Verification

Source baseline was published claim `fd6fc4f`. Changed source files were copied
byte-for-byte to the owner-authorized Linux VPS. Local test units had no network,
zero swap, 4 GiB memory, at most three CPUs and bounded runtime. Random-weight
technical GGUF and two nonzero technical adapters were checked against their
known synthetic fixture hashes. Signed documents and inputs were synthetic.

- Linux release `cargo test --offline --locked -p fdemailclassifier-core
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib verified_native_bridge_ -- --ignored --test-threads=1`: **PASS, 4/4**.
  These cover all seven role profiles, actual native loading, role isolation,
  deterministic finite technical features, unqualified adapted guards, retained
  snapshot budgets, revoked/expired observations, GPU and cancellation failures,
  corrupt adapter partial initialization, parent/child fork and native cleanup.
  Test-only counters prove no tracked FDEC native objects remain after partial
  failure or deterministic cancellation after base loading and after the second
  recheck. They do not instrument every allocation in the upstream library.
- The same bridge command without `synthetic-fixtures`: **PASS, 4/4**. The two
  extra deterministic cancellation hooks and native counters are compiled only
  for `cfg(test)` with synthetic fixtures and require serial execution.
- Existing focused `shared_binding_` tests: **PASS, 6/6** (four bridge tests
  were ignored in this particular command and explicitly executed above).
  Existing `shared_contexts_preserve_profiles_guards_and_lifetimes`: **PASS**.
- Linux `cargo build --offline --locked --release -p fdemailclassifier-core
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch`:
  **PASS**, without test-only hooks. Windows default/no-native focused selected
  manifest test: **PASS**. `cargo fmt --all -- --check` and `git diff --check`:
  **PASS**.
- Two controlled negative compilation probes were injected into a private
  temporary VPS source copy and restored byte-for-byte afterwards. The compiler
  rejected a sibling-module attempt to construct the token (E0451), concurrent
  mutable native sessions (E0499), and sending the session to another thread
  (E0277). These intentional compile failures are expected negative checks.

An independent model session found that an earlier candidate exposed an internal
native constructor accepting arbitrary protected models, and identified a final
cancellation window after recheck. The candidate was changed to require the
private, exclusively borrowed token and a final cancellation check, and the
reviewer found no further concrete blockers. The reviewer did not run tests.
Detailed logs and build files remain in the protected VPS task workspace.

## Changed source SHA-256

These hashes match the tested VPS files and local working files:

- `crates/core/src/inference/mod.rs`: `15d0b38f7f6010f8ea3b610bb3abf8c8d49923b1b3683f68e3f803e31d4580b0`
- `crates/core/src/inference/native.rs`: `e1850912498f3c2f8aa212c58483eef2622b64a85a61a5155a323a271fffab8f`
- `crates/core/src/models/selected/manifest/shared.rs`: `788657912de56bee9ef58570436580eebbf3561eef688c342ee9bcd7258265af`
- `crates/core/src/models/selected/tests/shared_binding_tests.rs`: `9ef3d4069af3ef18a6ba9117402d4703981ce1f0b173ca6ccb89535fd80b855f`
- `crates/core/src/models/selected/tests/shared_binding_tests/native_bridge_tests.rs`: `8d462f16c934bd1348d7c52f2943f935b066dff045683db4abf8628d5308c8aa`
