# FDEC-315 first single-role case: result

The unit in `profile1-start-v1.md` completed successfully and its nonce-bound
process gate, receipt, terminal and protected records were reconciled. All 24
invented short inputs completed the selected general role. The strict recount
found 24 full selected-role paths, zero guard denials, zero `SafeFallback`
results and zero retries. The trace also recorded the ordinary single-provider
composition branch for all 24 inputs; that branch is distinct from a
classifier `SafeFallback` result.

Against the retained three-role case, 15 of 24 complete structured results
matched; excluding security fields, 20 of 24 matched. The security role was
omitted and every security field in this profile was `unknown`. Equality of
wire values therefore does not establish an equivalent security assessment.
The median request time was 4.33 seconds, versus 8.70 seconds in the earlier
full-profile case. These separate diagnostic runs were not a controlled
throughput benchmark and the small invented set is not an accuracy measure.

Both in-unit and terminal memory peaks were 2,913,374,208 bytes, including
verification and filesystem cache. The in-unit snapshot recorded zero `max`,
`oom` and `oom_kill` events and 75,306 microseconds for each memory-pressure
total. This does not establish a service memory requirement.

A separate reviewer independently verified the process and retained result
chain, role traces, terminal and comparison aggregates without rerunning the
model. The full-profile comparison case used an older bootstrap without a
process-bound receipt, so its provenance remains within the trusted VPS
boundary. Neither case establishes real-mail permission, accuracy, effective
protection, production capacity or release readiness.
