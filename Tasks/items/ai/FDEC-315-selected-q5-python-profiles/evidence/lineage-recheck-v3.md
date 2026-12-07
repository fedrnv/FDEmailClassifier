# FDEC-315 retained selected inputs: isolated recheck

After the two recorded unsuccessful attempts, the changed read-only unit
`fdec315-lineage-v3`, invocation `94c1c8f14b3f4aceae75a355a7192ec3`,
completed with systemd `Result=success`, `ExecMainStatus=0`, an empty control
group and peak memory 2,880,700,416 bytes. The private error log is empty.
It used the previously qualified CPython 3.13 environment and the FDEC-313
protected verifier, whose public source SHA-256 was checked before execution.

The unit verified its own cgroup CPU, memory, swap and task limits, disabled
core dumps, separate network namespace, denied network socket creation and
absence of inherited sockets before reading private inputs. Its configured
properties were 9 GiB memory, zero swap, two CPUs, 128 tasks, private network
and `AF_ALG`-only address families. It ran the retained verifier twice and
required matching private state. That verifier checks the FDEC-295 selected
Q5 and source/cache chain, original manifest, description, adapters, guard,
private candidate and invented corpus, and links it to the retained FDEC-302
corpus. The detailed identities remain root-private.

This verifies retained diagnostic identity within the existing trusted VPS and
prior verifier boundary. It is not an independent rights decision, model
admission, real-mail permission or verification of a future case's inputs.
The earlier failed attempts remain recorded separately. No inference ran.
