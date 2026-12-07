# FDEC-315 first single-role case: start

After the three singleton guard controls, reconciled full-profile case and
gated synthetic control, `fdec315-case-1-v1` was started for the first general
role on the 24 retained invented short inputs. The published supervisor used
for this start had SHA-256
`64f1f2d5d0800ea12470f6681e5af80a4d2f7e49134154ab8702cc785247daa8`.
It checked the retained prerequisites, process identity, installed diagnostic
wheel and actual systemd isolation properties before releasing the process gate.

The live systemd observation reported invocation
`9b1551ebf4dc4f509b6935128a845f28`, main PID `1185060` and the matching unit
cgroup. The in-process receipt and terminal still require reconciliation. A
separate reviewer checked the supervisor's successful-path prerequisites and
noted that a failed or partial run needs an explicit accounting procedure;
its files and active marker must be preserved rather than silently retried.
This start record is not a result or model-use authorization.
