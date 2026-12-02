# Evaluated prompt compatibility checkpoint

Software candidate based on published claim `7aa9939`. The selected producers'
private training-prompt system text differs from the baseline prompt previously
used by the classifier. Its text is not copied into this repository. The
original producer's v2 inference descriptor is instead supplied explicitly,
checked against a caller-provided canonical digest and restricted to the pinned
Qwen model revision, chat options, decoding mode and token budgets. The caller
must separately bind that digest and model to an admitted package. Parsing a
descriptor, or providing its digest, does not confer admission or data rights.

The new optional classifier entry points format producer-style sorted compact
JSON and the pinned Qwen template. Messages or system prompts containing angle
brackets are rejected: substituting escaped characters would differ from the
evaluated text, and raw markers could become chat control tokens. This is a
conservative coverage limitation, not measured accuracy. The existing baseline
entry points and runtime are unchanged. The new path is not yet wired into the
runtime, model registry or FDFiles. Descriptor integrity, actual model identity,
current rights and quality remain separate requirements for real use.

Candidate Git blob IDs: `crates/core/src/classifier/mod.rs`
`ba2ba7ac39144ccbf759940634db5ebf2d5ebe23`,
`crates/core/src/classifier/tests.rs`
`c9ebb0925c697357e453b4366a1d55bb5cb6dc7a`. Policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

Windows x86-64, Rust 1.98.0, synthetic inputs only:

- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, eight tests,
  including the producer-format output, canonical hash from Python, bounded
  token budget, malformed and duplicate fields, unsupported model, options,
  altered digest and role-marker rejection before generation.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS.
- Python 3.14 and the pinned local Qwen tokenizer, loaded offline without
  model weights: the rendered synthetic prompt matches the Rust test fixture,
  and direct tokenization matches the producer's `tokenize=True`,
  `return_dict=False`, `add_generation_prompt=True`, `enable_thinking=False`
  template tokens (31 synthetic tokens). The tokenizer JSON SHA-256 was
  `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`;
  its tokenizer configuration Git blob was
  `417d038a63fa3de29cfde265caedae14d1a58d92`. An initial diagnostic compared a
  list to the library's default `BatchEncoding`, returned unequal, and was
  corrected to use the producer's explicit `return_dict=False`; no product
  result was accepted from that initial comparison.

These tests do not compare llama.cpp token IDs, exercise the trained weights,
establish selected-provider quality, authorize real email or complete FDEC-024.
No private messages, model weights, credentials or private prompt text are
included. The FDEC-087 current-authority boundary and D004 formal gate remain.
