# FDEC-024 structured engine checkpoint

Implementation candidate: `3122fb1`, based on published scope event `c5d45e0`.
The engine renders the Qwen training system prompt and chat structure, escapes
angle brackets in user-controlled JSON so they cannot become role tokens, limits
input and retries, and parses only complete, schema-valid v1 responses. JSON
escaping changes the textual representation of angle brackets, so accuracy
parity for those inputs is not claimed. A token-limit result, malformed response
or unavailable completion signal produces an unassessed abstention. Predictions
are explicitly uncalibrated advisory hard labels. No mailbox action is executed.

The native interface now reports end-of-sequence separately from token-limit;
existing model implementations without this signal fail closed. The default
512-token native context cannot fit the engine's full 2048 plus 512 token budget;
the caller must configure sufficient context or handle the safe fallback.

Windows x86-64, Rust 1.98.0:

- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, five tests.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`:
  PASS, four tests; the synthetic model test separately passed with
  `cpu_load_tokenize_and_generate_deterministically_on_technical_model -- --ignored`.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS.

Ubuntu 26.04.1 x86-64, Rust 1.98.0, owner-authorized VPS:

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp`: PASS,
  32 unit and two documentation tests; three random-model tests explicitly ignored.
- The same command with `-- --ignored`: PASS, three random-model tests.
- The lockfile and all changed implementation and test files had identical
  SHA-256 values on both systems. The random-weight fixture SHA-256 was
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
  no trained weights or real emails were used.

Tests cover prompt identity, role-marker escaping, valid and malformed v1 data,
duplicate fields/topics, invalid action, invalid UTF-8, output and token limits,
retry bounds, missing completion information, explicit input truncation and safe
abstention. They do not measure model quality or establish security guarantees.
FDEC-024 remains open: empirical threshold calibration and its authorization
are not established, and D004 formal closure remains gated by active D003.
No model admission, real-mail use, FDFiles integration or release is asserted.
