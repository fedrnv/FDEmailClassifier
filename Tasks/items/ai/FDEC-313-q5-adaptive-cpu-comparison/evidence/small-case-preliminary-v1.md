# FDEC-313 preliminary small-context case

On 2026-12-07 the selected Q5 three-role case with a 1280-token context and
512-token physical microbatch completed on the authorized CPU VPS, using the
24 inventor-created short inputs. The pinned controller verified and
reconciled its isolated unit. Initial accounting found 24 of 24 records,
24 schema-valid results, all roles completed in all 24, and zero recorded
errors, fallbacks or unconfirmed traces. Complete and full-path pairing were
eligible in this single case; this does not establish equivalence to the
control case, which was started separately.

The child process took approximately 217.2 seconds and reported a peak RSS of
1,203,167,232 bytes. The entire bounded cgroup peaked at 2,433,159,168 bytes;
its scope includes the surrounding verification work and is not the same
measurement as child RSS. These are preliminary measurements on a small
synthetic corpus, not evidence of accuracy, security, production rights,
capacity, deployment readiness or release. The other cases and independent
recount remain outstanding. Private inputs, identities and individual outputs
remain on the VPS.
