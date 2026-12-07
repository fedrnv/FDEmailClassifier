# FDEC-312 quantized local host interface

## Result and boundary

The Linux 64-bit, feature-gated `quantized_host_v1` provides opaque process-bound
registry, candidate, session, request, receipt, result and recheck types for a
trusted local Rust host. The host chooses any nonempty subset of three roles,
fixed or adaptive CPU context, supplies separately bounded original and
derivative use documents and fresh paired observations, and owns a resource
guard. The result remains bound to one receipt and the exact prepared input;
the same worker can recheck it without preparing another snapshot. A distinct
context-limit error and cancellation handle remain available.

The host still independently owns issuer trust, clock, current status and
rollback floor across operations, permission to process input, consent, lease
and an atomic publication fence. A successful call is not a rights decision,
model admission or permission to publish. The source and guard must have
bounded, nonblocking destruction and must not require Python's GIL. This task
does not add a Python binding, actual mail, trained weights, pruning, CUDA,
FDFiles integration, redistribution or a release.

The facade rejects inherited use after `fork` until `exec`. A Linux ELF
load-time origin marker is checked before global-budget access, including when
another runtime initialized the budget before the first host call. A missing
marker also denies access. On inherited candidate start, captured callback and
guard are intentionally not destroyed in the child. These checks do not make
arbitrary application code fork-safe or revoke references already returned.

## Verification

The source baseline was published claim `d7dfbb265e3f6a7f044ab92fee99f97afcb38bcf`;
the ten changed implementation and verification inputs are bound in
`evidence/source-v1.sha256` (SHA-256
`37c9c6a60c39396393085f7fff21df84c1b0363ee6d99cb9024979b9694e6157`).
The developer-policy SHA-256 is
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The authorized Linux x86-64 CPU VPS used Rust 1.98.0, an offline source
overlay and random technical Q8/Q5 weights, synthetic adapters and signed
observations. Its fixture-list SHA-256 is
`bb32fb9e3f3d06e54a0667132e6125ecd42a62f131e44b3db2c4e21190754e90`.
The isolated unit had private networking, two CPUs, a 9 GiB memory ceiling,
zero swap, 128-task limit, disabled core dumps and single-threaded tests.
Source and fixture hashes were checked before and after the unit.

`scripts/test-linux.sh` passed with these observed counts:

- Origin-marker and bounded fork tests: 2; external Rust consumer tests: 2;
  opaque-constructor compile-fail doctests: 3.
- Public host technical tests: 6, including every role subset on Q8 and Q5,
  adaptive long-input retry and fixed-context failure on both formats, exact
  input and cross-request receipts, wrong worker, both revocations, queue,
  cancellation, timeout, snapshot retention and inherited callback/guard.
- Existing quantized receipt/F16-denial test: 1; directly affected selected
  runtime tests: 19 passed and 2 fixture-dependent tests ignored.
- A separate release `cdylib` external consumer passed origin, fork-denial and
  exec checks. Its registry dependencies matched the checked-in Cargo lock.
  A normal non-synthetic shared build and the default tuple-denial test passed.

The public consumer's complete candidate-to-recheck flow is compiled from an
external crate; execution uses the internal synthetic fixture harness. The
native worker opens technical Q8/Q5 models, while general outputs use a
test-only stub. The Q5 synthetic lineage does not establish physical derivation
from its stated base. Snapshot, native-component and decode counts were sampled
around recheck; this does not establish peak RSS or trained-model accuracy,
throughput, security quality or service sizing. The `cdylib` is an external
test wrapper, not a PyO3 wheel or proof for every possible linker configuration.

The first Linux candidate run had two test assertion failures: the tests
expected `Unavailable` where the existing contract returns `InputRejected` for
a wrong input and `ClassificationFailed` for a revoked observation. Those
assertions were corrected; subsequent runs passed, including the final
hash-bound run and the expanded Q5 adaptive and receipt tests. On Windows,
`cargo test --locked -p fdemailclassifier-core --lib models::selected::tests --
--test-threads=1` passed 21 with 2 source-fixture tests ignored. `cargo fmt
--all -- --check`, standalone script `rustfmt --check` and `git diff --check`
passed. The Windows test did not exercise the Linux-only facade.

Independent agent `/root/integration_gap_review` reviewed the design, source
and tests without running the VPS checks. It identified inherited global-budget
and callback/guard fork hazards, two incorrect error expectations, external
consumer coverage and possible false-positive test-script results. The candidate
was corrected and rechecked; the reviewer found no remaining blocking defect.
This is not independent attestation of the VPS or of model-use rights.

AC-01 is supported by external compilation and technical Q8/Q5 host tests;
AC-02 by paired-use, receipt, queue, cancellation, timeout, resource and bounded
fork checks; AC-03 by ordinary-path, default-denial, normal-build, Windows and
independent-review evidence. Prior policy-denied cleanup targets were preserved.
