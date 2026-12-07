# FDEC-315 diagnostic lineage attempt

The diagnostic unit `fdec315-lineage-v2`, invocation
`4d3095dc1782479abd863d5450664bd0`, exited 1. Its private error log shows
that the retained FDEC-295 gate explicitly requires CPython 3.13, while the
launcher used `/usr/bin/python3`. The gate stopped before completing the
selected-input verification. The next changed attempt uses the already
qualified CPython 3.13 packaging environment and another unit identity.

The v1 error stream was discarded, so its failure cannot be attributed to this
same cause retroactively. Neither attempt ran selected-model inference.
