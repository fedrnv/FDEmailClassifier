# Host-controlled selected CPU runtime

Published execution baseline: `bc64057`. `SelectedRuntime::start_host_controlled`
consumes a preliminary protected bundle, rechecks its retained candidate against
supplied signed v2 use inputs, and starts the existing bounded CPU worker with
the exact rechecked transfer and its host guard. The request binding is derived
from that same retained observation. Failed conversion consumes the bundle;
its protected resources are released before the host guard in the origin process.
The worker retains both across startup timeout until the native loader exits.
The separate legacy `start` still does not accept a preliminary bundle.

This API explicitly delegates trust to its host process. It verifies signatures
and identities against the inputs the host supplies; it cannot establish that
the issuer is independently trusted, that the evidence establishes rights, or
that an external revocation has been delivered. A host that chooses its own
self-signed issuer can pass its own policy. The host must independently protect
its configuration, clock, current status and rollback floor, establish rights
and mailbox eligibility, and recheck current authority before every submission
and publication. A successful start may already be stale after a long model load.
The supplied guard is a lifetime mechanism, not proof of matching quota or rights;
it must originate with the bundle, be candidate-specific and have a nonblocking
Drop without the Python GIL or arbitrary user code. The API does not move mail or
execute suggested actions. Actual model admission and deployment are not granted
by this software change.

## Verification

- Windows x86-64 and Linux VPS: the exact native CPU test
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed with a fixed random technical GGUF and public test
  signatures. The public constructor started the real worker, produced a
  request-bound receipt, held the protected slot and host guard through
  shutdown, and released protected bytes before the guard.
- The same public constructor rejected an invalid signature, a fully valid v2
  grant and status signed by another issuer, an independently valid different
  grant, a v1 grant, wrong status digest, rollback floor, expired status and a
  correctly signed revocation. A positive control independently verified the
  second issuer's v2 signatures before the retained-candidate mismatch. Invalid
  CPU configuration and partial quota acquisition also failed, with bundle and
  guard released in order. The existing native test separately checks partial
  loader errors, unwind and startup-timeout resource retention.
- Isolated subprocesses simulate foreign PID for the bundle and the transfer,
  check that their guard destructor is not invoked, and require an execution
  marker plus successful child exit. They do not perform an actual fork or
  establish raw runtime fork safety. A native load cannot be forcibly stopped;
  the check/call race and resource hold until worker exit remain.
- Windows selected runtime tests passed 15 with one fixture ignored; doc tests
  passed 14. Windows clippy with synthetic fixtures and warnings denied,
  formatting and `git diff --check` passed. The first clippy run reported a
  test-only unused method without the native feature; restricting that helper
  to the feature fixed the diagnostic.
- Linux source archive SHA-256
  `20ddd4e4e6a0adbf87745908b899eb0265b482cf5caf6b08b5d14ecb1582512d`.
  Edited files were touched after extraction to ensure recompilation. The
  technical GGUF SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`,
  and llama.cpp revision is `29b52d398b294509746ec0a3f28948a3107c0213`.
- Independent review found an early-failure guard drop ordering risk, an
  inaccurate timeout claim and a weak second-issuer negative case; each was
  corrected. The final review found no other concrete blocking issue. The
  reviewer did not run tests or make an operational or legal decision.

Normalized source SHA-256 values:

- `crates/core/src/models/selected/manifest/native_preparation.rs`: `3a8c1d47c7ab210ddcab5a9fc14adc0ebd5407b2bbcf26501d23cb9750f90922`
- `crates/core/src/runtime/selected.rs`: `63c32dc5bc114a9f8186fb8e0b59f2af7ab59bd78ef0cd8301c7604155e09887`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `639e4745548fdae9a4599fb12c341a16dc46abb4127ec546707865cebba36a81`

Python does not yet expose this constructor. FDFiles has not connected the
host-controlled worker, and the actual candidate, rights, real mailbox eligibility,
release and full system integration remain unqualified. No trained weights,
private mail, CUDA, live activation or release was used.
