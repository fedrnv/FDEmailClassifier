# FDEC-315 first lineage recheck attempt

The first isolated read-only lineage recheck, unit `fdec315-lineage-v1`,
invocation `e53c3769b7624a119e04f05cbf622f99`, terminated with
`Result=exit-code`, `ExecMainStatus=1` and 18,874,368 bytes peak memory.
Its standard output and error were configured as null, so the failure cause
and how far verification progressed are not known. This is not a successful
lineage recheck and no selected-model inference was started.

A changed diagnostic attempt uses a new unit identity and a root-private error
log to capture the failure cause. Preserve this failed unit's result; do not
silently reinterpret it or overwrite previous protected observations.
