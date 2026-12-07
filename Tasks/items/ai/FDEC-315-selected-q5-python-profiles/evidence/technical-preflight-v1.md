# FDEC-315 random-model Python preflight

The isolated unit `fdec315-technical-v1`, invocation
`49457910bc9b443a99d1a8354045dad8`, completed with `Result=success`,
`ExecMainStatus=0`, an empty control group and peak memory 505,016,320 bytes.
Its private error log is empty. The unit checked its cgroup limits, network
namespace, restricted sockets and core-dump setting before using the public
random Q5 and synthetic adapters. Their published technical hashes and the
reused FDEC-032 test files were checked; the test ran from the previously
installed technical Python wheel rather than a source-tree import.

One existing security-only Python integration test passed without skips after
its synthetic-grant factory was replaced by the FDEC-315 public-test-key
signer. It exercised an invented input, receipt-bound result, same-worker
recheck, invalid arguments, stale observation failure and recovery. The unit
had a 4 GiB limit, zero swap and a two-CPU quota. This preflight did not use
selected trained weights or real mail; it did not exercise the newly built
diagnostic trace overlay or qualify its general-provider outputs.
