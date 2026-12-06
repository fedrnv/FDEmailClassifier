# FDEC-311 worker-owned identity recheck

## Result and boundary

A receipt-bound quantized result can request a point-in-time comparison from
its own shared worker through the existing bounded FIFO. The worker first
rejects an identity from another worker without touching its candidate. For
its own result it obtains two fresh paired observations from the host source,
keeps a single status anchor and monotonic time/floor within the check, and
rechecks the identity against its retained session. The request has a deadline,
cancellation control and a separate response. A blocked source cannot be
interrupted; the worker continues to own the session, guard and permits until
the callback returns and teardown completes.

This operation does not construct a second model snapshot or open another
native session, and it does not run inference. The host still owns issuer
trust, trusted time and antirollback across requests, input permission,
consent, lease, cancellation and atomic publication. Success is a point-in-time
comparison of supplied observations, not permission to publish or process real
mail. No real or historical mail, trained weights, rights decision, threshold
change, redistribution, pruning, CUDA, FDFiles integration or release was used.

## Verification

The authorized Linux CPU VPS used published claim `27c2876`, a hash-checked
source overlay, random technical Q8 and Q5_K weights, synthetic adapters and
signed observations. The committed tuple list contains only technical
fixtures and a synthetic canary. In the isolated unit, `scripts/test-linux.sh`
ran the new worker recheck suite (7 passed), directly affected selected runtime
tests (19 passed, 2 fixture-dependent tests ignored), and FDEC-310 quantized
bound-request tests (5 passed), then built the normal shared library without
synthetic fixtures or a private tuple list. The unit used a private network
namespace, a two-CPU quota, 9 GiB memory ceiling, zero swap, 128-task limit,
disabled core dumps and one test thread. Source and technical fixture hashes
were checked before and after the unit.

All seven Q8 role profiles successfully rechecked on their original worker.
Quota usage, permits and live native component counts matched before and after;
both source observations ran on the worker thread and saw the same live counts.
The shared native decode counter did not advance. Source inspection confirms
that the new command calls neither snapshot creation nor native open or
inference. These are boundary samples and code inspection, not continuous RSS
or transient-allocation measurements. A technical Q5 worker also rechecked;
cross-worker Q8/Q5 results and two workers with identical Q8 bytes were rejected
before their candidate was touched, and each healthy worker remained usable.
General outputs in these tests use a test-only stub; no trained-model accuracy,
throughput or Q5 generation claim follows. The synthetic signed Q5 lineage in
this test does not itself prove physical derivation from its stated base.

Tests exercised both grant revocations, invalid derivative-grant signature,
status change during a check, valid revision advance between commands, clock
and floor rollback within a check, timeout, cancellation, full queue, shutdown,
adaptive restoration, F16/ordinary worker rejection and quota release. A
negative status-expiry control uses time 180, when the status expires but the
grant remains valid to 200; time 179 succeeds. The test source can later supply
an older valid status because cross-request antirollback is a host obligation,
not a guarantee made by this worker. A bounded fork test holds the active
mutex and checks new-request PID rejection, foreign waiter rejection and shared
runtime child drop; it does not establish arbitrary fork safety or isolate a
reference already handed out before fork. The existing ordinary request path
inherited across fork remains unsupported.

Windows `cargo test --offline --locked -p fdemailclassifier-core
--no-default-features --lib runtime::selected::tests -- --test-threads=1`
passed 18 with one fixture-dependent test ignored. Local `cargo fmt --all --
--check` and `git diff --check` passed. Independent agent
`/root/integration_gap_review`, sharing the workspace, reviewed the design,
code and tests without running them. It identified the separate status-expiry
control, which was corrected and paired with the positive control. It found no
remaining blocking defect; this does not independently attest the VPS or toolchain.

An attempted cleanup of three task-owned local staging archive directories for
FDEC-308 through FDEC-310 was rejected by the automatic command policy, which
reported only "blocked by policy". The archives were left in place; no deletion
was attempted through another route. The current task's staging copy also remains.

AC-01 is supported by same-worker, Q5/Q8, counter and resource checks;
AC-02 by foreign-worker, paired-status and lifecycle tests; AC-03 by ordinary
worker rejection, existing bound-request tests, Windows and normal-build checks
and review. The tests do not establish trained-model quality or service sizing.
