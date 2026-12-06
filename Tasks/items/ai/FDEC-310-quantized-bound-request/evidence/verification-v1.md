# FDEC-310 quantized request binding

## Result and boundary

The shared worker now sends its own opaque, checked derivative identity over a
distinct internal response channel only with a successful complete outcome.
For adaptive requests this happens after the larger attempt and successful
restoration of the small session. An ordinary worker cannot turn an ordinary
success into a quantized response, even if an internal capability flag is
incorrectly set. Existing ordinary submission remains available; the legacy
F16 bound-result path remains unavailable for the quantized worker.

A separate crate-private request creates a one-use receipt with a unique marker
and a length-framed, domain-separated digest of the accepted prepared subject
and body. Receipt binding consumes receipt and result and checks that marker
and exact input. The resulting classification can be compared with a candidate
only through FDEC-308's fresh paired-use and retained-component recheck. This
does not prove issuer trust, clock, status antirollback, input permission,
lease, cancellation after return, runtime configuration or atomic publication;
the host remains responsible for those. In the test, comparison prepared a
second sealed candidate while the worker was running, which requires additional
memory and quota. This is not a measured service capacity or a claim that the
current comparison interface is the final lowest-memory host design.

## Verification

The authorized Linux CPU VPS used published claim `1d1d1ea`, a checked public
source overlay, random technical Q8/Q5 files, synthetic signed uses and a
technical-only tuple list. `scripts/test-linux.sh recovered-profile` ran the
corrected all-profile/candidate test (1 passed), existing selected runtime
tests including an ordinary-worker spoof check (19 passed, 2 explicitly
ignored fixture tests), legacy bound-result denial (1 passed), adaptive
compatibility across profiles (1 passed), and a normal shared library build
without the synthetic feature or technical tuple list. The original first
test unit passed the other four new tests and failed the all-profile test:
three simultaneous sealed candidates exceeded its fixed 512 MiB test quota.
The test was changed to drop each comparison candidate before opening the
next; the recovered run passed. Production code and the other four test bodies
were unchanged, and the original failure is retained in the VPS log.

The new tests exercise all seven role profiles, mismatched and identical
inputs across unique receipts, one-use receipt, truncated and oversized input,
valid and revoked signed candidates, different profile and a separately
signed Q5_K technical candidate, queue saturation, cancellation, timeout,
status change, adaptive success and failed restore, typed context-limit
failure, teardown and quota. The Q5 comparison does not execute a Q5 worker;
its synthetic signed lineage does not establish physical derivation from the
fixture's original base. The Q8 general outputs use a test-only stub, so no
quality or real native generation claim follows. A changed status within a
request is rejected by the existing status anchor before identity comparison.

A bounded fork test holds the shared runtime's active mutex and verifies PID
rejection for the new request and bound-result getter and nonblocking child
drop of the shared runtime. It does not prove arbitrary multithreaded fork
safety, protect an already handed-out reference, or cover the pre-existing
ordinary `SelectedRequest` inherited across fork. The host must not use that
ordinary inherited request path.

One initial compile attempt failed because a copied CMake cache referred to
the previous build directory; a fresh target corrected that. Its first build
then rejected target permissions before native compilation; setting the
task-owned target to owner-only corrected the environment. The subsequent
compile passed. All attempts and the functional test failure remain in the
VPS logs. Test units used private networking, two CPUs at most, 9 GiB memory,
zero swap, 128 tasks and disabled core dumps; source and technical fixture
hashes were checked before and after the completed checks. Windows
`cargo test --offline --locked -p fdemailclassifier-core --no-default-features
--lib runtime::selected::tests -- --test-threads=1` passed 18, with one
fixture-dependent test ignored. Local formatting and diff checks passed.

Independent agent `/root/integration_gap_review`, sharing the workspace,
reviewed the implementation and tests without running them. It identified
PID checks and inherited-lock cleanup, which were addressed, and stated the
fork and synthetic-fixture limitations above. It found no blocking defect;
its review does not independently attest the VPS or toolchain.

AC-01 is supported by worker-channel, profile and ordinary-worker tests;
AC-02 by receipt/input and candidate rechecks; AC-03 by lifecycle, adaptive,
legacy, Windows and normal-build checks and review. No real or historical
mail, trained weights, rights decision, threshold change, model distribution,
pruning, CUDA, FDFiles integration or release was involved.
