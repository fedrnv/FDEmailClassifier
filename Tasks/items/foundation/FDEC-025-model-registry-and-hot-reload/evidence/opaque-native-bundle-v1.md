# Preliminary opaque native bundle

Published execution base: `0c25142`. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
This is owner-approved D004 software work, not model admission or release.

On Linux and Windows the normal Rust build exposes an opaque
`PreliminaryNativeBundle`. Its preparation verifies caller-supplied signed
inputs against one retained `Arc<PreliminaryLanguageBoundCandidate>`, parses
the corresponding prompts, security heads and calibrations, retains protected
copies of all three model roles and copies the binding derived from the same
observation. The object retains the candidate and releases the three files
before releasing its per-candidate preparation slot. A concurrent or repeated
preparation of that exact candidate fails while the slot is held; failures
release the slot and staged reservations. Rechecking uses the retained
candidate and accepts a newer valid status for the same grant, while rejecting
revocation and a different correctly signed grant.

The caller supplies issuer, status digest, revision floor, clock and, on
Windows, a trusted staging directory. A check may become stale immediately;
the bundle itself is not a trusted status source, legal rights decision,
admitted model or executable classifier. Its fields, file paths and handles
are not public. The registry budget counts snapshot and staged file bytes,
not all parsed heap, descriptors, native contexts or other processes and
registries. Hosts must separately bound total candidates and memory. The PID
guard and child-drop strategy have not been tested with a real POSIX fork for
this new type. The timeout in the concurrent test cannot terminate a genuinely
stuck scoped worker; a hard wall-clock limit requires a process-level timeout.
The Python binding does not yet expose the bundle and must preserve its own
candidate permit and fork/drop boundaries when doing so.

## Verification

- Windows, Rust 1.98: `cargo test --locked -p fdemailclassifier-core
  models::selected --lib`: 25 passed, three original-artifact checks ignored.
  The new scenarios cover simultaneous preparation, candidate retention,
  signed grant changes, status updates/revocation and partial budget failure.
- Linux on the authorized VPS: the same command passed 25 and ignored the
  same three original-artifact checks. The three changed Rust files were
  transferred to an isolated source export and matched Windows SHA-256
  byte-for-byte; the existing build cache was reused. No actual model was used.
- Windows `cargo test --locked -p fdemailclassifier-core --doc` and the same
  command with `--features synthetic-fixtures`: one ordinary and 13
  compile-fail cases passed in each configuration. They include non-forgeable
  bundle fields, no direct runtime admission and borrowed observation lifetime.
  `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  formatting and `git diff --check` passed.
- Independent read-only model-session review found and prompted corrections
  to the concurrency test and negative controls. The reviewer did not run
  tests, establish model rights or authorize deployment.

Only public synthetic signatures and model bytes were used. The production
admission constructor, actual-model runtime validation, FDFiles integration,
current rights and mailbox authority remain open. No real mail, trained weights,
CUDA, model distribution or deployment occurred. Previously denied cleanup
targets were not touched.
