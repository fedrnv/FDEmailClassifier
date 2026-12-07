# Synthetic launcher checkpoint

The FDEC-313 resume admission passed with the qualified native 5.6 tooling;
its local evidence and event are retained alongside this checkpoint.

A synthetic-only, one-shot controller now records durable launch intent,
checks the live systemd unit and invocation identity before releasing a
bounded gate, and reconciles terminal state and cgroup occupancy before
clearing intent. Unknown and failed states retain evidence. Its entry point
requires externally pinned published source and a clean environment before
Bash starts. The private preparation switch remains disabled.

All task-local Python synthetic tests passed on Windows. An independent
review found no further concrete blocker in the synthetic path and identified
the external entry-point pin and clean environment as requirements for the
real synthetic-unit check. These tests and review do not qualify a real unit
or authorize access to selected weights.
