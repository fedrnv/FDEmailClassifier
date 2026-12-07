# FDEC-314 capped short case

On the authorized Linux CPU VPS, the published FDEC-314 controller ran and
reconciled one full-profile adaptive short case using 24 invented inputs. The
unit had a 3 GiB cgroup memory maximum, no swap, at most two CPUs, private
network, restricted sockets, no core dumps and bounded runtime. Inputs, build,
guard and corpus were checked before and after the case against FDEC-313.
The systemd unit reported success and exit status 0; its terminal proof was
reconciled. The same case was not retried.

The retained accounting reported 24 of 24 schema-valid responses with all
roles completed, no error, fallback, missing response or unconfirmed trace.
All 24 paired responses and security fields matched the FDEC-313 adaptive
baseline structurally. A separate reviewer independently read the two retained
small JSONL files, checked indices 0–23 and recounted both equality measures.
The reviewer relied on the retained strict-schema and role accounting rather
than independently reimplementing or rerunning the parser.

| Observation | 3 GiB case | FDEC-313 baseline |
| --- | ---: | ---: |
| Child peak RSS | 1,203,109,888 B | 1,203,167,232 B |
| Whole cgroup peak | 3,221,225,472 B | 2,433,159,168 B |
| Child elapsed | 212.635 s | 217.174 s |
| Median request latency | 8.664 s | 8.647 s |

The capped worker's last snapshot before exit recorded 32,557 `max` events,
zero `oom` and zero `oom_kill`; `some` and `full` memory-pressure totals were
each 656,245 microseconds. The peak reached the configured limit, with reclaim;
`max` alone is not an OOM. The last snapshot is not a final post-exit counter;
the separately observed systemd terminal was successful. The cgroup peak
includes verification and filesystem cache, not just model RSS. Different cache
and verification conditions and a single run do not establish a speed change.

These observations are limited to the small invented corpus and the measured
host. They do not establish real-mail accuracy, security effectiveness, rights,
production readiness or fit on a 4 GiB VPS. FDEC-314's separate long case is
still running; this document does not claim that it passed.
