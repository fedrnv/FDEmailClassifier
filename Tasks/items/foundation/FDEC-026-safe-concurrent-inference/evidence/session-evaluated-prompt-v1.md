# Evaluated prompt in an owned session

Software candidate based on published claim `ffd6199b0a5146a1856330caf577d133189e06c8`.
The opaque admitted-model token now has an internal optional evaluated-prompt
field. Runtime startup captures that descriptor with the model and the worker
uses it for every request; requests cannot select or replace the descriptor.
Legacy sessions with no descriptor keep the baseline path. No public admission
constructor was added. A future admission implementation must authenticate the
descriptor, bind it to the exact model and establish rights before constructing
the opaque token; a descriptor checksum alone is not model admission.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core runtime`: PASS, nine synthetic
  tests, including two queued requests with the same bound prompt, marker
  rejection before generation, queue bounds, cancellation and timeouts.
- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, eight
  synthetic tests. `cargo clippy --locked -p fdemailclassifier-core
  --all-targets -- -D warnings`, `cargo fmt --all -- --check` and
  `git diff --check`: PASS. The final feature-gated fixture test was added
  after the default-feature clippy run.
- With the clean pinned llama.cpp revision
  `29b52d398b294509746ec0a3f28948a3107c0213`, Visual Studio CMake on PATH,
  `FDEC_LLAMA_CPP_DIR` set to that checkout and `FDEC_TEST_GGUF` set to the
  random-weight technical fixture, `cargo test --locked -p
  fdemailclassifier-core --features llama-cpp
  owned_cpu_session_uses_bound_evaluated_descriptor -- --ignored`: PASS.
  This test constructs the token only inside the test, starts the actual CPU
  runtime and confirms rejection of a control-marker message through the bound
  descriptor. It does not measure model quality.
- Under the same conditions, `cargo test --locked -p fdemailclassifier-core
  --features llama-cpp qwen_producer_prompt_tokens_match_native_cpu --
  --ignored`: PASS. Native CPU token IDs equal all 31 IDs independently
  generated from the pinned Qwen tokenizer for the synthetic producer-format
  prompt in FDEC-024's `evaluated-prompt-compatibility-v1.md`. The technical
  GGUF SHA-256 is `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.

Git blobs in order: `crates/core/src/inference/mod.rs`
`6f3550a25c1fa9132b6e2e1f63acc1c62a071a06`, `inference/tests.rs`
`bba0d64ba3e817124d3379484325c9af5ae67de3`, `models/tests.rs`
`a625234ad5b8fb0ab370a41a6c43bc97198a6bb5`, `runtime/mod.rs`
`b7770a4f3c1ba2322c5cbfdf39b8bb2721c30ccc`, `runtime/tests.rs`
`eaf4b90fd600a15b31d53d3af200fba5f9bc8b58`.

The full native build took about 22 minutes after prior build-artifact cleanup.
Its test input and weights were synthetic. No real mail, trained weights,
production admission, CUDA, FDFiles activation or release was exercised. The
earlier native timing variability remains unresolved. Current model authority,
the actual admission constructor and D003/D004 formal acceptance remain open.
