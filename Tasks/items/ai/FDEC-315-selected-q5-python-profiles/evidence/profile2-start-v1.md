# FDEC-315 second single-role case: start

After the gated first single-role case completed and was reconciled, the same
published supervisor started `fdec315-case-2-v1` for the second general role
on the 24 retained invented short inputs. It rechecked the three guard
controls, synthetic gate, full-profile case and completed first profile before
releasing the process gate.

The live systemd observation reported invocation
`020767a56b34474db90e5dfa28cf6530`, main PID `1187088` and the matching unit
cgroup. The in-process receipt and terminal still require reconciliation.
This start record is not a result or model-use authorization; an interrupted
run must be preserved and accounted for rather than silently retried.
