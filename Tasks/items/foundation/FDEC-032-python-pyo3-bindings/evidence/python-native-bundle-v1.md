# Preliminary protected native bundle in Python

Published execution base: `85c3089`. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
This continues the owner-approved FDEC-032 software overlap and does not issue
inference admission or qualify a model, rights, mailbox or release.

`PreliminaryCandidate.prepare_native` creates the core's opaque protected
bundle from the same retained candidate and supplied signed inputs. On Windows
the caller must explicitly supply a bounded absolute local staging directory;
Linux rejects that argument. Preparation releases Python's GIL while staging.
One bundle per candidate may be live. The returned bundle retains the candidate
and its process-wide quota, and a `recheck` observation retains the bundle.
Bundle files are released before the candidate permit on ordinary destruction;
the PID guards reject inherited objects and avoid child cleanup of inherited
synchronization state. Errors are static and do not echo signed inputs or paths.
The immutable original `test_candidate.py` fixture was not changed; its Git
blob remains `82531fc8e4a53428979be77ecb32693d6f7f7e0c`.

The issuer, status digest, revision floor, clock and staging directory remain
independent host trust inputs. An observation can become stale, and the time
supplied before staging is not updated automatically. The opaque bundle exposes
neither classifier nor native file handles. No public admission constructor or
real model inference was introduced. The per-candidate/registry limits do not
cover all process memory or other registries. The direct GIL release was
reviewed in code; responsiveness under deliberately delayed staging was not
measured. The POSIX fork test uses a quiescent process, not fork during staging.

## Verification

- Windows, CPython 3.13: an ordinary wheel SHA-256
  `eb715c87ef9014d4a589478381cde5ff089457248102e0f05b41ccb080233c23`
  passed 19 tests with 11 explicitly skipped (test-feature and POSIX cases).
  The new focused cases covered retention, concurrent preparation, static
  errors, signed-grant mismatch, revocation and partial budget failure.
- A separate synthetic-feature wheel SHA-256
  `e8f8e4141bf9c82160f8fb23f4e4f8f1b719f2ddff6c09962d08957939d749a4`
  passed 27 tests with three POSIX cases skipped when
  `FDEC_EXPECT_SYNTHETIC=1`. The first run omitted that required setting and
  failed the feature-expectation test; the corrected run is recorded as FLAKY
  after a configuration failure under the repository retry rule. The ordinary
  wheel was restored afterwards and checked for absence of the synthetic factory.
- Linux on the authorized VPS, CPython 3.13.5: `cargo build --locked` for the
  Python binding, followed by `python -B -m unittest discover -s
  bindings/python/tests -p test_native_bundle.py -v`, passed all four new
  scenarios, including an isolated quiescent POSIX fork and parent recovery.
  The five changed binding/test files matched Windows SHA-256 at execution;
  a later EOF-only whitespace correction changed the test file. The Linux run
  used a locally built extension, not a Linux wheel.
- Windows `cargo test --locked --manifest-path bindings/python/Cargo.toml
  --target-dir target/python`: three passed. `cargo clippy --locked
  --manifest-path bindings/python/Cargo.toml --target-dir target/python
  --all-targets -- -D warnings`, formatting and `git diff --check` passed.
- Independent read-only model-session review found no concrete blocking defect;
  it identified the GIL measurement limitation above and did not run tests or
  assess rights or authorize deployment.

Only public test signing keys and synthetic model bytes were used. Actual-model
compatibility, trusted current authority, private-use rights, mailbox authority,
FDFiles integration and release remain open. No real mail, trained weights,
CUDA, model distribution or deployment occurred. Previously denied cleanup
targets were not touched.
