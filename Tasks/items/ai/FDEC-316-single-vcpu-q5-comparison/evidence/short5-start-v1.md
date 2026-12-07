# FDEC-316 one-vCPU first-general-plus-security case: start

After the full-profile `short7` case completed and was reconciled, unit
`fdec316-case-short5-v1` started the first-general-plus-security profile on the
same 24 invented short inputs. The host observed invocation
`04b933b7f2684455a9cf3dd1de96d50c`, main PID `1205054` and the matching unit
cgroup. The gated controller rechecked the previously completed cases and the
same 3 GiB, one-CPU, no-swap and private execution boundaries before release.

This start record is not a result or model-use authorization. The case must
finish and be reconciled before the long-input case. Preserve incomplete work
and never silently retry a failed or uncertain run.
