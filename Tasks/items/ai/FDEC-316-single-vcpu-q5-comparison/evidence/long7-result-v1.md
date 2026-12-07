# FDEC-316 one-vCPU long-input result

The unit in `long7-start-v1.md` completed successfully. Its gated process
receipt, strict recount, protected records and trace, successful terminal and
empty cgroup were reconciled. A separate read-only reviewer checked the input
binding, receipt, strict parser and trace without rerunning the model. The trace
and retained implementation support the observed first-role context limit,
adaptive retry, successful selected roles and context restoration. Native
entry markers alone do not prove execution of a particular kernel. The input
was not truncated; its individual classification remains private.

| Resource observation | One-CPU Python case | Retained two-CPU FDEC-314 Rust case |
| --- | ---: | ---: |
| Elapsed | 35.527 s for the bound Python request | 31.148 s for the Rust child process |
| Process peak RSS | 2,190,760 KiB at request record | 2,204,594,176 B for the child |
| Whole-unit cgroup peak | 2,819,543,040 B | 3,221,225,472 B |

The one-CPU request interval consumed 35.522 seconds of cgroup CPU time
(34.348 user and 1.175 system), including input preparation, result recheck,
record writes and `fsync`; throttling accounted for 0.104 seconds. Total
systemd CPU usage was 267.915 seconds including preparation and verification.
Its last in-unit snapshot recorded zero `max`, `oom` and `oom_kill` events,
and 100,973 microseconds for each memory-pressure total. The retained FDEC-314
case reached its 3 GiB cap and recorded reclaim but no OOM or OOM kill.

These single observations use different Python and Rust harnesses and different
measurement boundaries, cache and reclaim conditions. Their elapsed and memory
figures cannot be attributed solely to CPU quota and do not establish a service
capacity limit. A sampled RSS is not a guaranteed process peak after the sample;
cgroup peaks include verification and filesystem cache. Neither observation
establishes real-mail permission, accuracy, security effectiveness or release.
