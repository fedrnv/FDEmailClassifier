# FDEC-043 verification

- Published source base: 05cf91234a59a8d2ac49fad1e642771225734fc7. Tested source candidate tree: 88c5e1d0695acc9e96cc694fef74ab06458cd58d
  (local unpublished implementation and tests staged on the base, before closure records).
- Developer lifecycle SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
- Repository rules SHA-256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
- Environment: Windows x64, enabled Administrator, Rust 1.98.0, locked cached
  dependencies, offline Cargo and task-owned target/fdec043.
- Fixtures: deterministic synthetic content, reserved example.invalid addresses,
  mock inference, numeric loopback and temporary model marker bytes. No live mail,
  model weights, secrets, or external request in the focused product checks.

## AC-01

| Command or review | Expected and observed |
| --- | --- |
| cargo test --locked --offline -p fdemailclassifier-core --test security | PASS, 2 tests. Visible HTML text remained; markup attributes and selected inactive element content were omitted. Invalid input containing synthetic addresses yielded fixed display and debug diagnostics. |
| cargo test --locked --offline -p fdemailclassifier-core --lib prompt_matches_training_and_escapes_role_markers | PASS, 1 test. Supported structural role markers were escaped and original fields recovered only from the JSON data position. |
| rustfmt --edition 2024 --check crates/core/tests/security/main.rs | PASS. |
| Review docs/security/email-classification-privacy.md against the task, implementation, local links and cited primary references | PASS. Covers prompt injection, HTML isolation, egress, consent, training rights and log retention. Four local links resolved. |

The tests verify inert extraction and redaction of errors, with no assertion of
PII anonymization in prepared text, resistance to semantic instruction following,
host-level network policy, legal consent or operational retention enforcement.
HTML extraction is not a browser sandbox or a CSS-rendering test.

## AC-02

| Command | Expected and observed |
| --- | --- |
| cargo test --locked --offline -p fdemailclassifier-core --lib rejected_activation_releases_candidate_without_changing_active_snapshot | PASS, 1 test. Rejection retained the original snapshot, released the candidate reservation and kept the active revision at one. |
| cargo test --locked --offline -p fdemailclassifier-server --lib validates_full_requests_and_recovers_with_the_real_synthetic_worker | PASS, 1 test. Invalid and incomplete requests received explicit errors without submissions. Valid requests returned the expected synthetic result. Authority failure withheld batch results and the next valid call recovered. |

Only Markdown and test artifacts were added. There is no API, C ABI, schema,
model, licensing, or runtime-behavior change. No independent item review was
required by the accepted specification. The D007 gate and integrated independent
review remain pending.

The isolated checkout and its generated target/fdec043 directory are retained.
Automatic command review rejected the command that would have removed the owned
build directory and published closure. The tool reported blocked by policy and
provided no more specific reason. Cleanup, verified Done and the first version
request remain pending. The owner checkout and other worktrees were preserved.

Recovery checkout: C:/GitHub/fdec043-isolated at the published claim. Its
index contains the tested product paths and provisional task records. The
source-only tree is 88c5e1d0695acc9e96cc694fef74ab06458cd58d. Verify these
product file SHA-256 values before reusing the local checks:

- crates/core/tests/security/main.rs: 43b9708d996bfd80d676ee4970ea8b49a09804d9469a3d9da7fc5a022df592ab.
- docs/security/email-classification-privacy.md: 22ac717032a7ceaaab41360ea0e74b75387df528cd4d25d430aa04e38de4a187.
