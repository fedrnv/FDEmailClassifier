# FDEC-315 first singleton guard control: start

After the random-model technical preflight and bootstrap selftest completed,
the first selected-input singleton control was started in unit
`fdec315-case-deny1-v1`, invocation `2110a00bd5f34ab5b45413bac65a746e`.
It uses the installed diagnostic wheel without the selected private guard,
the 833 provider role and the first retained invented input. The public
bootstrap file was checked against its local published hash before launch.

An independent host-side observation while the unit was running found main
PID `1175808` in the exact unit cgroup and in a network namespace distinct from
PID 1. Systemd reported a 9 GiB memory maximum, zero swap, a two-CPU quota,
128 tasks, zero core size, private networking and `AF_ALG`-only address
families. The bootstrap separately checks process-bound isolation and exact
helper, installed-wheel and protected input identities. The diagnostic log
and case records remain root-private.

This is a start record only. No terminal outcome, guard denial, successful
classification, model quality, production authority or release is claimed.
The case must be reconciled before another selected profile is started; do not
silently restart it after an uncertain observation or failure.
