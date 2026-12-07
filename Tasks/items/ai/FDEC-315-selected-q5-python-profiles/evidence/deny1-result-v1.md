# FDEC-315 singleton guard control: 833 provider

The unit and invocation recorded in `deny1-start-v1.md` completed with
systemd `Result=success`, `ExecMainCode=1`, `ExecMainStatus=0` and an absent or
empty cgroup. The protected case record contains one attempted invented input
and an unattributed API rejection. The diagnostic trace shows, in order, the
833 role starting, its general guard denying the selected tuple, a backend
error and the worker ending. There were no marked native guard, tokenization,
generation or security entries in that request. The strict recount reported
one guard denial and no full path or fallback.

The last in-unit resource snapshot and systemd terminal both reported a peak
of 2,943,332,352 bytes; the snapshot recorded zero `max`, `oom` and `oom_kill`
events. Each memory-pressure total was 80,612 microseconds. The peak includes
the retained-input verification and filesystem cache, not only inference.

A separate read-only agent inspected the private trace, records, recount and
systemd terminal, confirmed the event ordering and aggregate, and checked that
the retained case files are root-private. The reviewer did not rerun inference.
The start event records a live PID and unit invocation, but the case itself has
no nonce-bound process receipt linking its two output files to that invocation.
The observation therefore relies on the trusted root VPS and saved host-side
evidence; it is not an independently signed or process-attested receipt.

This verifies only the tested general-role denial on one invented input. It
does not qualify the remaining roles, classify real mail, establish accuracy,
model rights or production readiness.
