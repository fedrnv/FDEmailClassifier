# Security specialist implementation checkpoint

Candidate based on published claim `2afebc4a2506cbf218f5a97fc35996c21bb4c490`.
The authenticated package metadata and historical source describe separate
spam and phishing heads with F32 linear weights `[1, 1024]`, bias `[1]`,
canonical subject/body JSON and validation-only binary logit margin bands.
The selected phishing band has no positive cutoff. This checkpoint does not
copy or execute trained head weights or private records.

Within the classifier scope, the candidate prepares the canonical input for
the existing cancellable security-feature interface; parses the selected
bounded safetensors layout; checks caller-supplied artifact digests; computes
a private float32 head score; and parses a validation-band document bound to
the head digest, explicit target and language. A score is bound to the head
that produced it. Missing groups and policies abstain, as do missing scores,
one-sided uncertain regions and values outside the observed range. No
probability is inferred. Duplicate policy keys, incompatible layouts, changed
digests, nonfinite values, invalid inputs and unsafe prompt markers fail closed.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, 15 tests.
  The feature-to-score-to-band path used an artificial email, mock encoder and
  synthetic head; it covered one-sided cutoffs, cancellation, truncated input,
  invalid features, tampered files, duplicate policies and head mismatch.
  An independent PyTorch 2.15 CPU `linear` calculation on a synthetic dense
  1024-element vector returned `30.77294921875`; Rust matched within `0.00002`.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features
  llama-cpp -- -D warnings`: PASS with the pinned clean llama.cpp checkout and
  Visual Studio CMake on PATH. An initial run detected a chunk-iteration lint,
  which was corrected; two later invocations failed during build setup because
  the llama.cpp path and then CMake path were missing. The final invocation
  used both required settings and passed. `cargo fmt --all -- --check` and
  `git diff --check`: PASS.
- The separate test target created for this candidate was removed with
  `cargo clean --target-dir` after verification, releasing 322.8 MiB. The
  shared native build cache and unrelated workspaces were preserved.

Git blobs in order: `crates/core/src/classifier/mod.rs`
`21d09af8953ff4bbec1496d978d8bfaaed5b2add`, `security.rs`
`49465f1d910acb2c012f802050f9320955f9a461`, `security/tests.rs`
`4744b95a258777f5afeed845bf79d835e531875f`, and classifier `README.md`
`fb491882bf2264cce2c376ec8cb92bd1672ea408`.

The caller still must bind the correct base encoder, head, calibration, target,
language and request to an independently admitted classifier. A caller-supplied
digest does not establish licensing, consent, numerical parity or model quality.
The actual trained model's numerical tolerance near thresholds is unqualified.
The code is not wired to the complete selected classifier or FDFiles and does
not authorize real-mail processing, D004 acceptance, deployment or release.
