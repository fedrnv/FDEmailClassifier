# Preliminary Python request-bound results

Published execution base: `5520574`. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The accepted execute readiness is `readiness-bound-result-execute-v1.json`.
This continues the owner-approved synthetic-only FDEC-032 software overlap;
the existing scope event also covers the fixed-input core fixture.

`submit_bound` obtains the selected request's unique core receipt. `wait`
consumes the request without holding the GIL and yields no classification.
`bind` checks the same normalized input and a newly verified signed observation,
consuming the receipt and result. The resulting opaque object retains the
candidate and rechecks signed use before returning strict result JSON. Its
types cannot be constructed or pickled from Python. It does not configure or
authenticate a trusted host policy, ensure one-time publication, bind a mailbox
lease, or provide an admitted model. Documentation describes these boundaries.
Inherited session/request synchronization objects are forgotten without locking
in a forked child; PID checks reject their use. The future Rust admitted-session
entry also checks PID before startup and forgets a foreign-process bundle. An
actual admitted bundle was not constructed to exercise that last path.

## Verification

- Windows, CPython 3.13 and Rust 1.98: a local synthetic wheel built using
  `python -m maturin build --locked --manifest-path bindings/python/Cargo.toml
  --features synthetic-fixtures`; `python -B -m unittest discover -s
  bindings/python/tests -v` passed 24 cases with two POSIX-only tests skipped.
  This wheel was built before the final additional foreign-process bundle drop
  guard; the affected entry is not constructible in Python. Its final source was
  subsequently built and tested on Linux and built in the normal Windows wheel.
- The normal Windows wheel built and installed with the same command without
  `--features`; the same suite passed 16 cases, skipped ten feature/POSIX cases,
  and explicit assertions confirmed that `_synthetic_bound_classifier` and
  `_synthetic_wait_taken` are absent. Wheel SHA-256:
  `d24fcf3c985365e8cb139cfa62145aa4e99f25bbf028d50ffa3873263e2e0d6f`.
- Linux on the authorized VPS, CPython 3.13.5 and Rust 1.98: `cargo build
  --locked --manifest-path bindings/python/Cargo.toml --features
  synthetic-fixtures`, followed by the same unittest discovery, passed all 26
  tests. Tests include active-worker and waiting-thread cancellation, exact
  input and truncation, changed grants and status, single consumption,
  inherited active and completed handles, child destruction, and parent
  continuation. The interpreter warned about `fork` in a multithreaded process;
  these isolated bounded tests do not qualify general fork support. The five
  changed Rust/test sources were checked byte-for-byte against Windows by SHA-256.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets --features synthetic-fixtures -- -D warnings`,
  Rust formatting checks and `git diff --check` passed. An earlier Clippy run
  failed on two collapsible conditionals, which were corrected before rerun.
  `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python` passed the three binding unit tests.
- Independent read-only model-session review found and prompted improvements to
  the active-wait/fork tests, PID guard and documentation. The reviewer did not
  run tests and did not verify rights or authorize deployment.

Candidate Git blobs: `src/lib.rs` `6f69def60ed55671c0c82ec322ac088aed6b352a`;
`src/bound.rs` `c27b849d3865064e6305461a53ab8ed039207198`;
`src/candidate.rs` `cf85bef531706438d7d2e568265c7f71dddb8bc7`;
`tests/test_bound_result.py` `539c6ed87703f54d98dc60aa3174291a6d874e3b`;
core `runtime/selected/synthetic.rs` `3bf44d0863d64441c18b03e01622d33a16b199d4`.

The development source export, synthetic artifacts and wheel remain in their
isolated test locations for audit; no trained weights, real mail or credentials
were used. Previously rejected cleanup targets were not touched. Remaining work
includes a trusted admitted bundle that binds actual native components to the
retained snapshots, rights and current authority, and a FDFiles-owned atomic
lease/status/publication coordinator. FDEC-032 and the release remain open.
