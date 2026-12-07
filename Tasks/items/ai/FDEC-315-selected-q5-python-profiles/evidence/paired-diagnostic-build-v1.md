# FDEC-315 paired diagnostic wheel build

The unit `fdec315-diagnostic-build-v1`, invocation
`f78cffa6bd984ff2a5e9191ba16b077d`, completed with systemd `Result=success`,
`ExecMainStatus=0`, an empty control group and peak memory 2,893,074,432 bytes.
Its private error log is empty. The two CPython 3.13 Linux release wheels
compiled in separate target directories and separate lock-bound Cargo homes;
the recorded compiler times were 1 minute 58 seconds and 1 minute 59 seconds.
The unit used a 9 GiB memory ceiling, zero swap, a two-CPU quota, private
networking, restricted address families and disabled core dumps.

Before and after the paired builds the task-scoped checks validated the
private diagnostic source inventory and two pinned trace-only transformations,
the retained selected Q5 chain, selected guard, pinned Cargo/rustc and
llama.cpp source, and observed system build-tool identities. The 87 locked
registry archives were staged into independent Cargo homes and verified with
their checksums and retained index summaries. Local script hashes were compared
to the transferred shell and bootstrap before launch. The build remains within
the trusted VPS, system-tool and Python/maturin boundary; the result is not an
independent reproducible-build attestation or production authority.

The diagnostic wheel without a private guard and the separately qualified
diagnostic wheel use the same source and feature list. Both extensions contain
the selected static trace markers and neither contains the inspected synthetic
Python export marker. This quick content observation does not yet establish
their installed identities, all native flags, exact role guard enforcement or
runtime trace correctness. No model was loaded or inference run in this unit.
