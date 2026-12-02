# CPU security-feature implementation checkpoint

Candidate based on claim `d35d476a7da00dc40dee3ef49d27dc5819340bed`.
The authenticated selected classifier identifies the FDEC-161 phishing and
FDEC-181 spam heads. Their historical source lineage uses the frozen Qwen
encoder with canonical subject/body JSON, tokenizer special-token insertion
disabled, a 2048-token limit, mean pooling over at most the last 128 final
hidden states and RMS normalization with epsilon `1e-8`. The two private
selected head files have weight shape `[1, 1024]` and bias shape `[1]`.
No head values, private prompt or mail were copied to this repository.

The CPU backend now provides bounded, cancellable security features through
the inference trait. Unsupported implementations fail closed. Input and output
sizes, vocabulary size and hidden dimension are bounded; embeddings mode and
the native cancellation callback are reset after use. This only provides
features: it does not load or authenticate the security heads, apply their
calibration, verify the selected model, grant authority or classify real mail.
The caller must supply the original canonical input and authenticate the exact
encoder. GPU execution of this new method is unsupported; no CUDA was tested.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- On the existing random-weight technical Qwen fixture, Python 3.14 / PyTorch
  2.15 computed independent float32 reference vectors from final hidden
  states. The native f16 GGUF CPU result matched all 32 vector components within
  absolute tolerance 0.02 for both a 10-token and a 159-token synthetic JSON
  input; the latter verifies the final-128 window. This does not establish a
  numerical tolerance or quality for the actual 0.6B trained model.
- With the pinned llama.cpp revision
  `29b52d398b294509746ec0a3f28948a3107c0213` and the technical fixture,
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  security_features_match_independent_cpu_reference -- --ignored`: PASS.
  It also checks over-budget input, cancellation, callback reset, subsequent
  generation and repeated features. The random GGUF SHA-256 was
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`:
  PASS, five tests and three explicit fixture-test ignores; the relevant
  security-feature fixture was run separately above. The default unsupported
  capability test also passed. `cargo fmt --all -- --check` and
  `git diff --check`: PASS. Feature-enabled clippy was still running when this
  checkpoint was prepared and is not included as passing evidence here.

Git blobs in order: `crates/core/src/inference/mod.rs`
`18104e01dc4ae34838cdf9eb830762f103692da6`, `native.rs`
`71f0594aae9c60c8fbc9ae6431467e6022d31845`, `native/shim.cpp`
`40b671d18feec5f17ae7d7c7f231a169af673b62`, and `tests.rs`
`c505d94df771db4dbcec47b2c22e9fd2fde3e92a`.

Current consent/review authority, actual model identity, specialist head and
calibration execution, real-mail use, D003/D004 acceptance and release remain
open. No trained weight, private email, key, dataset or production service was
used for these checks.
