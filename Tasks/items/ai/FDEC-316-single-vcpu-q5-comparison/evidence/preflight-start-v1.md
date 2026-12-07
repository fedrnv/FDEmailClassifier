# FDEC-316 one-vCPU preflight

After the published controller's synthetic tests and execution admission,
the copied public-code files on the private VPS matched their published hashes.
Unit `fdec316-case-selftestgate-v1`, invocation
`0373aa5bc5334da6bd300a39c1a439b2`, exercised the new gate, exact wheel and
helper checks, private empty-bytecode prefix and synthetic trace with a 3 GiB
memory cap and one CPU quota. It exited successfully and was reconciled with
an absent or empty cgroup. Its systemd memory peak was 58,974,208 bytes and
CPU usage was 402,967,000 nanoseconds. This did not run the selected model.

The subsequent ordinary-wheel singleton denial control started as unit
`fdec316-case-deny1-v1`, invocation `78eacf466ddb443e91cce62459cb90c1`.
The live host observation recorded PID `1202747` in the matching unit cgroup;
the controller checked its interpreter, gate, wheel identity, networking and
resource limits before release. This is a start record only: its terminal,
trace and result must be reconciled before selected inference. An interrupted
or failed control must be preserved and accounted for, never silently retried.
