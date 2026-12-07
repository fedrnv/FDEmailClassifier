# FDEC-315 preliminary private wheel build

At published task code `eaad452`, the owner-authorized CPU VPS completed unit
`fdec315-private-wheel-v1`, invocation `e7302a43e6274198b3d2af0e94a44e7c`.
Systemd reported `Result=success`, `ExecMainStatus=0`, `SubState=exited` and
1,226,907,648 bytes peak memory. Configured properties were 9 GiB memory,
zero swap, 200% CPU quota, 128 tasks, zero core size, private networking and
`AF_ALG`-only address families. These are unit properties, not an independent
in-process isolation attestation. The build used shared LoRA, AVX2 and the
small CPU microbatch, with no synthetic-fixture feature, and produced a private
CPython 3.13 Linux wheel. The compiler log reports a release build; actual
extension contents and native configuration still require verification.

The selected-guard structural helper passed three synthetic tests on Windows
and Linux and observed exactly the three expected role entries in the selected
guard. This is a consistency check against local manifest and metadata, not an
independent verification of those files or weights. A subsequent full archive
inventory check matched 247 files and 61 directories after the build; the
checker rejects extra or missing paths, links and modified files. Its synthetic
tests passed on Linux; two POSIX-only tests were skipped on Windows. The
post-build check cannot alone prove that the tree was unchanged throughout the
build. The earlier `tar -df` comparison did not detect extra files.

An independent read-only reviewer identified limitations in build-input
provenance, process-bound isolation and selected-input verification. The
preliminary wheel remains root-private and is **not qualified for selected
inference**. Reconcile toolchain, native-source and registry inputs, actual
wheel/extension and guard, and exact FDEC-295/313 private lineage; qualify
default denial and the technical path before any selected-model run. No model
was loaded and no mailbox data or production grant was used in this build.
