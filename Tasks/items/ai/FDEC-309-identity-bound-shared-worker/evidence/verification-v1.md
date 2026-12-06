# FDEC-309 quantized worker identity fence

## Result and boundary

The worker captures one opaque FDEC-308 derivative identity from its startup
paired observation, rechecks that identity after the native session opens, and
retains it privately for the life of the worker. Adaptive larger and restored
sessions compare the same identity before and after each open. The completed
request compares it again against a fresh paired observation. Existing signed
checks around individual model operations and the request-wide status anchor
remain in place. Identity errors suppress the complete result and are not
treated as native context exhaustion. The timeout, cancellation, native owner,
host guard and quota lifetimes retain their existing boundaries.

This is not a public result receipt, input binding, authority decision or
atomic publication fence. Shared `execution_binding` remains absent and the
legacy F16 bound-result method still refuses the quantized worker. The trusted
host remains responsible for issuer, time, antirollback, input permission,
lease, cancellation and authorization at publication. No trained weights,
real or historical mail, production grant, redistribution, pruning, CUDA,
FDFiles integration or release was involved.

## Verification

On the authorized Linux CPU VPS, `scripts/run-linux.sh all` combined published
claim `03ae2c1` with a SHA-256-checked public source overlay and used
hash-checked random technical fixtures, synthetic signed uses and a dedicated
technical-only tuple list. The qualified unit ran the identity worker tests
(3 passed), adaptive worker tests (9 passed), legacy bound-result denial (1
passed), strict role revocation tests (1 passed) and mock route tests (3
passed), followed by an ordinary shared LoRA library build with no synthetic
feature or technical tuple list. The unit used a private network namespace,
one test thread, two CPUs at most, a 9 GiB memory ceiling, zero swap, a
128-task limit and disabled core dumps. Source overlay and fixture hashes were
checked before and after. Synthetic general output is a test-only stub where
the respective tests use it; these results do not establish trained-model
quality, real native generation, rights or service capacity.

The test-only fault corrupts the retained derivative size immediately before
the actual identity comparison. It demonstrated startup rejection, no result
in each of seven profiles, and failure on both sides of larger and restored
opens and on the large result's final check. Each case checked resource and
quota release. Both original and derivative revocations were exercised at
startup and at startup-after, larger-before/after, final and restore-before/
after boundaries. An already revoked status is rejected by signed startup
verification; a changed status within one request is rejected by the existing
status anchor before the identity recheck. The test records the reached source
boundary and does not claim both mechanisms ran for the same observation.

After the full run, a test-only helper and scenario were added for a valid
signed status advance between two requests, and an `identity` runner mode was
added. The production files and previous test bodies did not change. A second
isolated `scripts/run-linux.sh identity` run checked the final overlay and
fixtures and repeated the focused identity suite, including the new scenario
(4 passed). A separate `scripts/run-direct-linux.sh` unit passed the existing
direct native role and failed-observation test (1 passed), with the same
isolation and fixture checks. Only that runner was added after the focused
identity run; source and tests were unchanged.
It uses one synthetic provider and a stub output; it is not an accuracy or
native generation measurement. `cargo fmt --all -- --check` and
`git diff --check` passed locally.

Independent agent `/root/integration_gap_review`, sharing this workspace,
reviewed the design, implementation and tests without running them. Its
findings on separately testing both revoked grants and distinguishing startup
verification from the status anchor were addressed. It also reviewed the
status-advance test and found no blocking defect. The review does not attest
the VPS, toolchain or test execution.

AC-01 is supported by startup, seven-profile and adaptive identity tests;
AC-02 by mismatch, revocation, anchor, cancellation, timeout and teardown
cases; AC-03 by legacy denial, mock/direct compatibility, ordinary build and
review. The actual trained model's quality and production authorization
remain unresolved.
