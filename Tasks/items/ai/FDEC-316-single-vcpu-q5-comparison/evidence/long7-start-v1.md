# FDEC-316 one-vCPU long-input case: start

After both short cases completed and were reconciled, unit
`fdec316-case-long7-v1` started the full three-role profile on the retained
invented long input. The host observed invocation
`e5e842daf3a540d681f133f1bd7ff0d3`, main PID `1206049` and the matching unit
cgroup. The gated controller rechecked the previously completed cases and the
same 3 GiB, one-CPU, no-swap and private execution boundaries before release.

The probe uses local request index 0 for the retained corpus row 24. This is a
single diagnostic observation and its individual classification must remain
private. This start record is not a result or model-use authorization. Preserve
incomplete work and never silently retry a failed or uncertain run.
