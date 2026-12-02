# Windows protected-handle native loading

Candidate based on published claim `d9c9a7348d2cc1e1610e84ecb124f93b76878e61`. The Windows native adapter duplicates the registry's protected read-only handle into a C stream, resets the shared file position, and retains the stream until the native context and model are destroyed. A guard excludes concurrent loading or use of the same snapshot and retains its budget reservation. The existing path-based loader remains available. This is an internal integration; it creates no admission authority or public admission constructor.

The following Git blob identities bind this evidence to the candidate files, in order: `inference/mod.rs` 428b3602ae71ba739e7f17e85eb9d8b77e69f413; `inference/native.rs` 1e88ad7f805683a594b8acc626c5b3185307e1cb; `inference/native/shim.cpp` 06ffd58dc6dba9e4bcfd95dc8435ae7d3a1727bd; `inference/tests.rs` dd931e863630b8d04b102b54398e7054649bfc2d; `inference/README.md` dca1a9f9a786ecd3d10ce404cc225e393e1459a9; `models/windows_snapshot.rs` f096f4f1ba2ad90249571a9cb27634f746a30b0d; `models/tests.rs` e882f709f76cda09aa20431b225b501f9562df97; `models/README.md` e1411afc509057033f688bb430a6fde81b123b41; `runtime/tests.rs` 0cd4099afa8520ec5f4d43455c2cf01de6a3fffd. All paths are under `crates/core/src/`.

## Verification

Windows CPU; pinned local llama.cpp source; random-weight technical GGUF, 15,676,512 bytes, SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`. No trained weights, real email, or CUDA were used.

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp windows_exclusive_snapshot_loads_native_and_retains_budget -- --ignored`: passed. Verified native loading, exclusion of concurrent use, protection against reopening, retained model lifetime and budget, tokenization, deterministic generation, finite features, cancellation, invalid-file handling, and cleanup of the test cache.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp cpu_load_tokenize_and_generate_deterministically_on_technical_model -- --ignored`: passed, exercising the original path loader.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`: five passed, three ignored.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`, `cargo fmt --all -- --check`, and `git diff --check`: passed.

An initial test compilation exposed an E0618 name shadowing error in the new test fixture; it was corrected before the successful checks above. These checks do not establish classifier quality, use rights, current consent, production admission, or release readiness.
