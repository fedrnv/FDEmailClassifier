# FDEC-316 one-vCPU full-profile result

The unit in `short7-start-v1.md` completed successfully. Its gated process
receipt, strict recount, protected records and trace, successful terminal and
empty cgroup were reconciled. All 24 invented short inputs completed their
selected roles with strict-schema results; the recount found no error,
`SafeFallback`, unrun input or retry. A separate read-only reviewer checked the
receipt, strict parser, ordered trace, terminal and aggregate without rerunning
the model.

Against the retained FDEC-315 full-profile two-CPU case on the same invented
inputs, 23 of 24 complete results matched, and all three security wire fields
matched in all 24 pairs. The executor's per-field recount found the one
difference in topics; status, priority, suggested action, schema version and
security matched in all 24 pairs. The observations do not establish which
output is correct or why the one result differed.

| Observation | One CPU, this case | Two CPUs, retained FDEC-315 case |
| --- | ---: | ---: |
| Median request time | 13.920 s | 8.696 s |
| p95 request time, nearest rank | 14.277 s | 9.019 s |
| Largest request-time process `ru_maxrss` | 1,208,376 KiB | 1,205,088 KiB |
| Whole-unit memory peak | 2,832,814,080 B | 2,957,623,296 B |
| Whole-unit systemd CPU usage | 566.717 s | 647.194 s |

The one-CPU request interval consumed 335.089 seconds of cgroup CPU time
(334.662 user, 0.427 system), including field preparation, bound-result
rechecks, record writes and `fsync`; throttling accounted for 0.971 seconds.
The prior case did not record a comparable request-phase CPU delta. The
one-CPU in-unit memory snapshot recorded zero `max`, `oom` and `oom_kill`
events; `some` and `full` pressure totals were each 91,089 microseconds.

The two cases used different memory caps (3 GiB versus 9 GiB), verification
and cache conditions, and sequential rather than randomized execution.
Whole-unit CPU and cgroup peaks include preparation, file verification and
cache, so they do not isolate inference or establish a service sizing rule.
Request-time RSS snapshots are cumulative process maxima at those instants,
not total memory or a guarantee against a later peak. The two-run p95 values
are sample order statistics, not a population latency distribution.

The earlier baseline lacks a nonce-bound process receipt and its historical
Python bytecode execution cannot be independently established; see
`baseline-wrapper-review-v1.md`. Neither case establishes real-mail permission,
accuracy, security effectiveness, concurrent capacity or release readiness.
