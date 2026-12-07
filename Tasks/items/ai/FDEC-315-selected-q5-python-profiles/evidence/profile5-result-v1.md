# FDEC-315 first-general-plus-security case: result

The unit in `profile5-start-v1.md` completed successfully and its nonce-bound
process gate, receipt, terminal and protected records were reconciled. All 24
invented short inputs completed both selected roles. The strict recount found
24 full selected-role paths, zero guard denials, zero `SafeFallback` results
and zero retries. The trace also recorded an ordinary single-provider
composition branch; that branch is distinct from a classifier `SafeFallback`.

Against the retained three-role case, 20 of 24 complete structured results
matched, and all three security wire fields matched in all 24 pairs. Spam and
phishing each produced eight `clear` and 16 `unknown` values, with no `flagged`
values; malware is unsupported and remained `unknown` throughout. These
observations do not establish detection quality, safe thresholds or equivalence
on real email. Median request time was 4.52 seconds versus 8.70 seconds in the
earlier full-profile case; these separate diagnostic runs were not a controlled
throughput benchmark.

Both in-unit and terminal memory peaks were 2,849,337,344 bytes, including
verification and filesystem cache. The in-unit snapshot recorded zero `max`,
`oom` and `oom_kill` events and 92,992 microseconds for each memory-pressure
total. The highest request-time process `ru_maxrss` snapshot was 1,008,896 KiB;
this cumulative Python-process RSS snapshot does not cover possible later
peaks or all cgroup resources. These observations do not establish a service
memory requirement.

A separate reviewer independently verified the process and retained result
chain, role traces, terminal and comparison aggregates without rerunning the
model. The full-profile comparison case used an older bootstrap without a
process-bound receipt, so its provenance remains within the trusted VPS
boundary. Neither case establishes real-mail permission, accuracy, effective
protection, production capacity or release readiness.
