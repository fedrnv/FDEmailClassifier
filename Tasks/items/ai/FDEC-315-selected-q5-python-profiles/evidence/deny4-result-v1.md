# FDEC-315 singleton guard control: security provider

The unit and invocation recorded in `deny4-start-v1.md` completed with
systemd `Result=success`, `ExecMainCode=1`, `ExecMainStatus=0` and an absent or
empty cgroup. The protected case record contains one attempted invented input
and an API rejection. The diagnostic trace shows the security role starting,
its guard denying the selected tuple, a classifier error and the worker ending.
There were no marked native guard, tokenization, generation or security entries
in that request. The strict recount reported one guard denial and no full path
or fallback.

The last in-unit snapshot and systemd terminal both reported a peak of
2,913,763,328 bytes; the snapshot recorded zero `max`, `oom` and `oom_kill`
events. Each memory-pressure total was 63,198 microseconds. The peak includes
retained-input verification and filesystem cache, not only inference.

A separate read-only agent inspected the private trace, records, recount and
systemd terminal, confirmed the event ordering and aggregate, and checked that
the retained case files are root-private. The reviewer did not rerun inference.
The start event records a live PID and unit invocation, but the case itself has
no nonce-bound process receipt linking its two output files to that invocation.
The observation relies on the trusted root VPS and saved host-side evidence;
it is not an independently signed or process-attested receipt.

This verifies only the tested security-role denial on one invented input. It
does not classify real mail, establish accuracy, model rights or production
readiness.
