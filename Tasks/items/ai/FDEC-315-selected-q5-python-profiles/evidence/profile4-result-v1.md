# FDEC-315 security-only case: result

The unit in `profile4-start-v1.md` completed successfully and its nonce-bound
process gate, receipt, terminal and protected records were reconciled. All 24
invented short inputs completed the selected security role. The strict recount
found 24 full selected-role paths, zero guard denials, zero `SafeFallback`
results and zero retries.

Each of the three security wire fields matched the retained three-role case on
all 24 inputs. Spam and phishing each produced eight `clear` and 16 `unknown`
values, with no `flagged` values; malware is unsupported and remained
`unknown` for all 24. This does not establish detection quality, safe
thresholds or equivalence on real email. No complete structured result or
non-security portion matched the full case; the two general roles were omitted.
The median request time for this role-only case was 0.179 seconds. Separate
diagnostic runs are not a controlled throughput benchmark.

Both in-unit and terminal memory peaks were 2,839,613,440 bytes, including
verification and filesystem cache. The in-unit snapshot recorded zero `max`,
`oom` and `oom_kill` events and 73,359 microseconds for each memory-pressure
total. The highest request-time process `ru_maxrss` snapshot was 812,236 KiB;
this cumulative Python-process RSS snapshot does not cover possible later
peaks or all cgroup resources. These observations do not establish a service
memory requirement.

A separate reviewer independently verified the process and retained result
chain, role traces, terminal and comparison aggregates without rerunning the
model. The full-profile comparison case used an older bootstrap without a
process-bound receipt, so its provenance remains within the trusted VPS
boundary. Neither case establishes real-mail permission, accuracy, effective
protection, production capacity or release readiness.
