# Preliminary native components from one observation

Published execution base `8e92daa`. Developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Only public test signing keys and synthetic model bytes were used. This is
owner-approved D004 software overlap, not model admission or a release.

A crate-private, test/synthetic-feature-only preparer borrows one
`PreliminaryVerifiedUse` and its retained candidate. It parses both prompts,
heads and calibrations from that exact selected snapshot, using the retained
canonical prompt identities, the corresponding head digest and the observed
language. It then stages the three model roles using existing Linux sealed-file
or Windows exclusive-handle mechanisms and compares each staged digest with
its role on the same candidate. The resulting internal value retains the
observation, protected models and parsed classifier components together. It
does not construct `AdmittedModel` or `AdmittedSelectedBundle`, expose a public
constructor, run inference, establish rights or activate a registry selection.

The observation uses caller-supplied issuer, status, revision floor and clock.
It can become stale immediately. A test explicitly shows that an older
observation can still prepare snapshots after a later status revokes the grant;
this is not proof of current permission. Future real admission must obtain and
recheck trustworthy current authority, establish rights, bind these exact
components to actual native models, and enforce freshness at use/publication.
The registry budget tracks snapshot and staged-file reservations, not all
process RSS: parsed prompts, bounded head vectors and JSON temporaries consume
additional memory. Prompt fixtures currently have equal bytes, so their test
does not independently detect swapping different prompts. Windows tests verify
digest identities and exclusive access after cache mutation; they do not read
the staged bytes directly in the new test. Existing Windows snapshot tests cover
its copy verification and handle isolation.

## Verification

- Windows Rust 1.98: `cargo test --locked -p fdemailclassifier-core
  models::selected --lib` passed 24 cases and ignored three original-artifact
  cases, before adding the stale-observation assertion. The two directly
  affected `observed_native_preparation` cases passed again after that change.
- Linux on the authorized VPS: the same selected-registry command passed 24
  cases and ignored the same three original-artifact cases. The new synthetic
  tests checked three distinct model roles, retained sealed bytes after cache
  mutation, protected lease lifetime, stale observation, and reservation
  release on partial failure. Windows tested the corresponding exclusive
  staged files and cleanup. Source SHA-256 values of the new preparer and
  final test source matched Windows and Linux; the later documentation-only
  compile-fail example was added on Windows after the Linux source export.
- `cargo test --locked -p fdemailclassifier-core --doc --features
  synthetic-fixtures` passed one ordinary and ten compile-fail cases,
  including external inaccessibility of the internal preparation module even
  when the feature is enabled. Default `cargo check`, synthetic-feature Clippy
  with `-D warnings`, formatting and `git diff --check` passed.
- The first implementation check failed due to a missing Rust closure type;
  after correction the first two synthetic tests failed because their expected
  cross-head abstention and deliberately tight budget configuration were
  wrong. Both fixtures were corrected and the affected tests passed. An initial
  Clippy run flagged unnecessary `drop` of a non-Drop observation; it was
  removed and the affected checks passed.
- Independent read-only model-session review found no remaining concrete
  blocking issue after identifying the freshness, prompt-fixture and memory
  accounting limits above. The reviewer did not execute tests.

Git blobs: `manifest.rs` `a2bd474e995e81188dc1c7e6c3f42ff78dfdb970`;
`manifest/native_preparation.rs` `a9951b024de76a14ca54c1ab9bcb6d23eb16e214`;
`selected/tests.rs` `d40132bc6a530303babca7be2e6cbe6c7de07951`.
The isolated synthetic Linux export and build cache are retained for audit.
Previously denied cleanup targets were not touched. Real model rights, current
trust, native bundle admission and FDFiles activation remain open.
