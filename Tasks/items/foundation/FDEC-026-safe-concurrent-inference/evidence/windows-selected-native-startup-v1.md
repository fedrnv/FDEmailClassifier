# Windows selected native startup and teardown

Candidate based on published claim `629b880e9a4f443c019df12c4d6932a718bd4fac`; Git blob `crates/core/src/runtime/selected/tests.rs` `7ecfc2ddee8921afb6c7b8fef045f7d0a1135346`. This adds a test only, without an admission constructor or production behavior changes.

On Windows CPU, the test copies the existing 15,676,512-byte random-weight technical GGUF (SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`) into a test-owned cache, verifies it through the registry and stages three independent protected handles to the same technical model. It constructs synthetic, test-only admission objects and starts the actual selected runtime. The test verifies the three handles and their registry reservations survive while the native session is active, then waits for their release and all three global permits after shutdown. It also forces the third load to reuse the first handle and verifies failed startup releases both earlier native models, handles, and permits. The test removes its own copied fixture and verifies its directory is gone. It does not exercise the separate selected-registry bundle-staging API or establish actual-model compatibility.

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp windows_selected_native_startup_retains_and_releases_protected_leases -- --ignored`: passed.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp runtime::selected::tests`: five passed, one ignored (the technical-fixture test above, run separately).
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`, `cargo fmt --all -- --check`, and `git diff --check`: passed.

The existing pinned local llama.cpp source was used. No trained weights, real mail or CUDA were used. This is progress evidence, not proof of classifier quality, permission, actual-model inference, FDFiles integration or release readiness.
