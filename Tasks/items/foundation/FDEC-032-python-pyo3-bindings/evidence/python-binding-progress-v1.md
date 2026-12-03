# FDEC-032 Python binding progress

The owner-approved software work is based on published claim
`042efb4411839b7323a560408b6d3b24ecf4c8fd`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows x86-64, Python 3.13.17, Rust 1.98.0, PyO3 0.23.5 and maturin 1.10.2.
The Python workspace has a separately locked dependency graph; no dependency,
wheel, model or dataset is approved for external distribution by this work.

The local wheel exposes typed version-1 result validation, bounded field/MIME
preparation, privacy-safe errors, and a selected-runtime adapter that accepts
only a core-admitted bundle from trusted Rust. Python startup currently fails
explicitly because core has no public admitted-bundle constructor. The normal
wheel has no synthetic backend. A feature-gated test wheel contains a fixed
self-test with no caller-supplied text; it exercises the existing core general
classifier with synthetic metadata, not the selected multi-model runtime.
No mailbox integration, real model use or model qualification is claimed.

Verification of this candidate:

- Both normal and synthetic wheels built locally with pinned maturin and were
  installed in a task-owned Python virtual environment. Six
  Python unittest cases passed for each. They cover strict v1 multi-label and
  unknown data, malformed and duplicate fields, bounded MIME/HTML preparation,
  unadmitted-model failure, feature isolation and privacy-safe invalid Unicode.
  The synthetic build additionally exercises the fixed synthetic classifier
  and distinct timeout, cancellation, capacity and unavailable error mappings.
- Before the privacy fix, an independent malformed-Unicode probe found that
  the previous candidate left its input in a `UnicodeEncodeError.object`.
  Input extraction was changed in the Rust boundary; the new tests exercise
  both the public wrapper and native entry points and verify static errors,
  absent attached input and absent exception context. This is a changed
  candidate and a stronger boundary check, not an unchanged PASS after FAIL.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml
  --target-dir target/python --all-targets --all-features -- -D warnings`,
  `cargo fmt --manifest-path bindings/python/Cargo.toml -- --check` and
  `git diff --check`: PASS. `mypy 1.17.1 --strict --cache-dir NUL` passed
  for both typed Python source files after an initial `Any` return was corrected.
  `cargo test --locked --manifest-path
  bindings/python/Cargo.toml --target-dir target/python --all-features`
  compiled and passed; it contained zero Rust unit/doc tests, so behavioral
  evidence is the installed-wheel Python suite above. Wheel inspection confirmed
  `py.typed`, the native stub and exactly one extension in each wheel.
- Normal and synthetic wheel SHA-256 values were respectively
  `b5d49df89847a1c7e4d14aefb140da5871828b0e4590e6fbbf667bdd8089d287` and
  `00f67d6599f1d3a95bb0a13268e410c9a2e901560c213a3cbc26d840ad8071e9`.
  The task-owned build environment and the final two wheel directories remain
  available for continuation; they contain no real data.

Automatic approval review rejected deletion of the newly created
`audit-tools/fdec032-test-venv`, `audit-tools/fdec032-wheels-normal` and
`audit-tools/fdec032-wheels-synthetic` directories, stating only `blocked by
policy`. Their sizes were 15,304,313, 1,311,245 and 1,358,297 bytes. They remain
untouched; no alternate deletion was attempted. This unresolved cleanup is not
reported as completed.

FDEC-032 remains incomplete: an actual Python-side admitted-bundle entry point
is unavailable and the existing selected runtime does not expose a separately
owned cancellation handle to Python while `wait_classification` consumes its
request. Do not claim real inference, full cancellation support, AC completion,
FDFiles activation, task closure or release. Next in a fresh task-scoped turn:
revalidate the existing owner-owned FDEC-026 claim and assess a narrowly scoped
public cancellation handle for the selected runtime, with synthetic concurrent
checks; then resume FDEC-032 and wire the handle. FDEC-087 current-authority
and actual-model gates remain separate. No real mail, trained weights or CUDA
were used.
