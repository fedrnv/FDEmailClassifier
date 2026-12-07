# FDEC-313 preliminary fixed-context control

On 2026-12-07 the selected Q5 three-role case with a fixed 2048-token context
and 512-token physical microbatch completed on the authorized CPU VPS, using
the same 24 inventor-created short inputs as the small-context case. The pinned
controller verified and reconciled the isolated unit. Initial accounting found
24 of 24 records, 24 schema-valid results, all roles completed in all 24, and
zero recorded errors, fallbacks or unconfirmed traces. Complete and full-path
pairing were eligible in this case; individual outputs have not yet been
independently compared.

The child process took approximately 220.0 seconds and reported a peak RSS of
1,467,711,488 bytes. Its cgroup peaked at 2,437,099,520 bytes. The paired small
case reported child peak RSS of 1,203,167,232 bytes, approximately 18.0% lower;
its cgroup peak was 2,433,159,168 bytes. Cgroup peaks include surrounding input
verification and are not the same measurement as child RSS. Single-run timing
differences are not a reliable throughput estimate.

These are preliminary measurements on a small synthetic corpus, not evidence
of accuracy, security, production rights, capacity, deployment readiness or
release. The long-input cases, paired-output comparison and independent recount
remain outstanding. Private inputs, identities and individual outputs remain
on the VPS.
