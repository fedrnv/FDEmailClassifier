# FDEC-308 quantized execution identity

## Scope and implementation

The separate crate-private identity is constructed only from a successfully
rechecked original and derivative use and their retained candidate. It binds
the original selected execution binding, signed source base identity and
size, lineage record, quantized base identity and size, canonical format,
both signed adapter identities and sizes, selected role profile, derivative
grant and evidence, and originating process. Its fields and comparison are
private; it has no public conversion to the legacy result binding. A failed
paired recheck, retained snapshot check or comparison invalidates the checked
candidate, including unwinding during validation.

The source F16 base is verified while preparing the signed lineage; it is not
retained for this quantized candidate. Actual retained derivative and selected
adapter snapshots are checked using their recorded digests, descriptor sizes
and profile presence. Their content immutability relies on Linux kernel seals;
the metadata check is not a fresh byte-by-byte hash. Unselected adapter
identities remain signed but their files are not claimed to be loaded.

## Verification

On the authorized Linux CPU VPS, the isolated source copy combined published
claim `2830bf6` with the task's public source overlay. Its six overlay files
were SHA-256 checked before and after the offline checks. The task script ran
the shared-binding suite with no default features (15 passed), the identity
suite with shared LoRA and synthetic fixtures (4 passed), and a normal shared
LoRA library build without synthetic fixtures. A repeat touched the source
timestamps before running the same checks to require recompilation. All tests
used synthetic signed records and files, one test thread, and no trained model
or real mail. The isolated units had a two-CPU quota, 9 GiB memory ceiling,
zero swap, 128-task limit, restricted socket family and disabled core dumps.

The tests cover all seven role profiles and Q8_0, Q4_K_M and Q5_K_M records;
independently valid changed candidates; source, derivative and adapter changes;
both signed grants and evidence; installation; mismatched and advanced status;
both revocations; invalid signature; fail-closed unwind; damaged retained
digest, size and adapter presence; and quota release. They also reject a
parent-owned candidate and identity in a forked child with a bounded wait.
This focused fork check is not a guarantee about arbitrary multithreaded fork.
Alternative signed candidate tests change interdependent signed fields
together, so they demonstrate rejection of different complete candidates,
not an isolated mutation proof for every individual field. Existing lineage
tests reject relabelling and inconsistent sizes.

Independent agent `/root/integration_gap_review`, sharing the same workspace,
reviewed the implementation and tests without running them. It found no
blocking implementation defect and identified the fork timeout and retained
shape negative checks, which were added. The review does not independently
attest the VPS, toolchain or synthetic results.

AC-01 is supported by signed-candidate/profile tests and retained negative
checks; AC-02 by fresh paired observations, mismatch, revocation and fork
tests; AC-03 by existing shared tests, the normal build and engineering
review. This is an internal identity only: it does not bind a worker result,
authorize actual inference or publication, establish current rights, quantify
trained-model quality, or provide an FDFiles integration. Issuer trust, clock,
status antirollback, input permission, lease, cancellation and atomic
publication remain host obligations.
