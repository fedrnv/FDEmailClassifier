# FDEC-315 two-general-role case: result

The unit in `profile3-start-v1.md` completed successfully and its nonce-bound
process gate, receipt, terminal and protected records were reconciled. All 24
invented short inputs completed both selected general roles. The strict recount
found 24 full selected-role paths, zero guard denials, zero `SafeFallback`
results and zero retries.

Against the retained three-role case, 16 of 24 complete structured results
matched; excluding security fields, all 24 matched. The security role was
omitted and every security field in this profile was `unknown`. Equality of
wire values therefore does not establish an equivalent security assessment.
The median request time was 8.60 seconds, versus 8.70 seconds in the earlier
full-profile case. These separate diagnostic runs were not a controlled
throughput benchmark and the small invented set is not an accuracy measure.

Both in-unit and terminal memory peaks were 2,818,420,736 bytes, including
verification and filesystem cache. The in-unit snapshot recorded zero `max`,
`oom` and `oom_kill` events and 76,159 microseconds for each memory-pressure
total. The highest request-time process `ru_maxrss` snapshot was 1,017,548 KiB;
this cumulative Python-process RSS snapshot does not cover possible later
peaks or all cgroup resources. These observations do not establish a service
memory requirement.

A separate reviewer independently verified the process and retained result
chain, role traces, terminal and comparison aggregates without rerunning the
model. The full-profile comparison case used an older bootstrap without a
process-bound receipt, so its provenance remains within the trusted VPS
boundary. Neither case establishes real-mail permission, accuracy, effective
protection, production capacity or release readiness.
