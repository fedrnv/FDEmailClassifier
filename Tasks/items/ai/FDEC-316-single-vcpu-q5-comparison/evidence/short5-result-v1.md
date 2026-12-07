# FDEC-316 one-vCPU first-general-plus-security result

The unit in `short5-start-v1.md` completed successfully. Its gated process
receipt, strict recount, protected records and trace, successful terminal and
empty cgroup were reconciled. All 24 invented short inputs completed their
selected roles with strict-schema results; the recount found no error,
`SafeFallback`, unrun input or retry. The ordinary single-provider composition
branch recorded in the trace is distinct from a classifier `SafeFallback`.
A separate read-only reviewer checked the receipt, strict parser, ordered
trace, terminal and aggregate without rerunning the model.

Against the retained FDEC-315 matching two-CPU case on the same invented
inputs, 23 of 24 complete results matched, and all three security wire fields
matched in all 24 pairs. Topics matched in 23 pairs; status, priority, suggested
action, schema version and security matched in all 24. The observations do not
establish which output is correct or why the one result differed.

| Observation | One CPU, this case | Two CPUs, retained FDEC-315 case |
| --- | ---: | ---: |
| Median request time | 7.194 s | 4.519 s |
| p95 request time, nearest rank | 7.445 s | 4.687 s |
| Largest request-time process `ru_maxrss` | 1,010,456 KiB | 1,008,896 KiB |
| Whole-unit memory peak | 2,825,846,784 B | 2,849,337,344 B |
| Whole-unit systemd CPU usage | 404.607 s | 445.099 s |

The one-CPU request interval consumed 172.347 seconds of cgroup CPU time
(171.254 user, 1.093 system), including field preparation, bound-result
rechecks, record writes and `fsync`; throttling accounted for 0.506 seconds.
The prior case did not record a comparable request-phase CPU delta. The
one-CPU in-unit memory snapshot recorded zero `max`, `oom` and `oom_kill`
events; `some` and `full` pressure totals were each 87,045 microseconds.

The two cases used different memory caps (3 GiB versus 9 GiB), verification
and cache conditions, and sequential rather than randomized execution.
Whole-unit CPU and cgroup peaks include preparation, file verification and
cache, so they do not isolate inference or establish a service sizing rule.
Request-time RSS snapshots are cumulative process maxima at those instants,
not total memory or a guarantee against a later peak. The two-run p95 values
are sample order statistics, not a population latency distribution.

The earlier baseline has a nonce-bound process receipt, but its historical
Python bytecode execution cannot be independently established; see
`baseline-wrapper-review-v1.md`. Neither case establishes real-mail permission,
accuracy, security effectiveness, concurrent capacity or release readiness.
