# FDEC-315 second singleton guard control: start

After the first singleton control was reconciled, unit
`fdec315-case-deny2-v1`, invocation `1948b44ccd6c449a81c2a7bd2515b740`,
was started with the diagnostic wheel without the selected private guard,
the 1234 provider role and the first retained invented input. The public
bootstrap file matched its locally published hash before launch.

A host-side observation while the unit was running found main PID `1177545`
in the exact unit cgroup and in a network namespace distinct from PID 1.
Systemd reported a 9 GiB memory maximum, zero swap, a two-CPU quota, 128
tasks, zero core size, private networking and `AF_ALG`-only address families.
The bootstrap also checks process-bound isolation and exact helper, wheel and
protected input identities. The diagnostic log and records remain private.

This is a start record only, not a result or model-use authorization. The
case must be reconciled before another selected profile is started; do not
silently restart it after an uncertain observation or failure.
