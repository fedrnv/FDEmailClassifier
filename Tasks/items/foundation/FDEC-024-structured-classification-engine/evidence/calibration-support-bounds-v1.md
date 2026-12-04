# Security calibration support bounds

At published execution base `ea3e46e`, a supported calibration could assert an
empirical cut even when that class contained fewer examples than the declared
minimum tail size. It also accepted support configuration outside the producer's
`2..=100000` range, impossible aggregate row counts, and a fitted threshold
outside the measured range. The `training/calibration/calibrate.py` producer
requires those support bounds, limits the whole observation bundle to 100000
rows, and selects its threshold from measured candidate scores.

The Rust parser now rejects these impossible supported policies, including
checked-add overflow. A cut requires at least its declared minimum tail count
in the corresponding class; a missing cut remains valid without that class
meeting the tail minimum. These are necessary consistency checks only: class
counts do not establish that the specific empirical tails actually exist, that
the inputs are licensed, or that a model is sufficiently accurate.

Windows local CPU with synthetic heads and calibration documents:

- `cargo test --locked -p fdemailclassifier-core classifier --lib`: PASS,
  20 tests.
- `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib`:
  PASS, nine tests.
- `cargo test --locked -p fdemailclassifier-core models::selected::tests --lib`:
  PASS, eight tests; two original-input cases ignored in this run.
- After adding overflow and lower-bound negative cases,
  `cargo test --locked -p fdemailclassifier-core impossible_calibration_support_and_threshold_are_rejected --lib`:
  PASS, one test.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. A later source
  comment and extra test cases did not change production behavior.

Before the edit, read-only inspection of the already verified archive's two
calibration metadata documents showed that their support configurations and
threshold ranges satisfy the new necessary inequalities. That inspection did
not run the modified Rust parser on the originals. No model inference, real
mail, project secret, CUDA, external deployment or model admission was used.

Reviewed Git blob IDs: `classifier/security.rs`
`61ddf3b54a44bf60ea9105f16bf81bea9d5eb9bb` and
`classifier/security/tests.rs` `638df86f4743ecf83d4c10142bc786a7a8f1fcc6`.
Previously denied cleanup targets were not touched. FDEC-024, D003/D004,
current model-use authority, numerical qualification and release remain open.
