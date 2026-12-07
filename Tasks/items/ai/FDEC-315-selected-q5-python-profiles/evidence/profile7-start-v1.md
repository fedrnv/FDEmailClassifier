# FDEC-315 full-profile selected Q5 case: start

After all three singleton guard controls completed and were recounted, unit
`fdec315-case-7-v1`, invocation `73d2d6cc6524478a98aa5856c2843262`, was
started with the private diagnostic wheel, all three roles and the 24 retained
invented short inputs. The published bootstrap file matched the version used
for the preceding controls before launch. The random-model Python preflight,
bootstrap selftest and paired diagnostic build had completed successfully.

A host-side observation while the unit was running found main PID `1180196`
in the exact unit cgroup and in a network namespace distinct from PID 1.
Systemd reported a 9 GiB memory maximum, zero swap, a two-CPU quota, 128
tasks, zero core size, private networking and `AF_ALG`-only address families.
The bootstrap also checks process-bound isolation and exact helper, wheel and
protected input identities. The diagnostic log and records remain private.

This is a start record only, not a result or model-use authorization. The
case must be reconciled before another selected profile is started; do not
silently restart it after an uncertain observation or failure. As with the
singleton controls, this first full-profile case does not have a nonce-bound
process receipt and relies on the trusted root VPS and saved host observations.
