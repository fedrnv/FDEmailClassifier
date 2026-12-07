# FDEC-315 security-only case: start

After the gated partial cases 1 through 3 completed and were reconciled, the
published supervisor started `fdec315-case-4-v1` with only the security role
on the 24 retained invented short inputs. It checked the required guard
controls, synthetic gate, full-profile case and completed prior profiles
before releasing the process gate.

The live systemd observation reported invocation
`5340d73c3b884f6490ed402ddf4edcc4`, main PID `1192497` and the matching unit
cgroup. The in-process receipt and terminal still require reconciliation.
This start record is not a result or model-use authorization; an interrupted
run must be preserved and accounted for rather than silently retried.
