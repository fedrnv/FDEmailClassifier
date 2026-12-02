# Selected producer-description verification checkpoint

Candidate based on `374d14130d366a88af351e3550634e4e1e619ae7`. In addition to
the atomic snapshot checks, `prepare_verified` checks a digest-bound
`fdec-frozen-selected-classifier/v1` description before reading component files.
It checks the selected general field route, validation role, provider prompt
contract hashes, specialist head and calibration hashes, and the declared
security encoder input. The original description allows fallback; this check
does not implement or authorize fallback.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core models::selected`: PASS,
  four synthetic tests; one explicitly ignored original-description test was
  run separately. Incorrect routes, head hashes, duplicate selection fields,
  changed description digest and invalid components fail closed.
- `cargo test --locked -p fdemailclassifier-core
  original_selection_description_matches_producer_format -- --ignored`: PASS
  with the original `classifier.json` streamed directly from the previously
  authenticated local archive into the test process. Its expected SHA-256 was
  `5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`.
  The test derives component identity values from that same description, so it
  establishes format and internal relationship compatibility only. It does not
  independently verify the component files or authority. No private descriptor
  copy, trained weights or real mail was written or executed for this check.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. An earlier format
  check ran while a test file was being edited and failed; formatting was applied
  before the final passing check. Synthetic test caches clean their own files;
  the existing build cache remains available.

Git blobs in order: `crates/core/src/models/selected.rs`
`e82c536f07fc9d4e306e5031e0a8555100ca0990`, `selected/tests.rs`
`b47c47ffbcef2246e8f47d0db13c3471ecaa45dc`, and models `README.md`
`469276872ecf311ea13dcb8c73c194c259341f61`.

The caller must independently authenticate the expected description digest and
the GGUF file identities, which are not contained in the selection description.
This check does not establish licensing, current consent, producer-to-GGUF
provenance, numerical parity, inference admission, FDFiles activation or release.
