# FDEC-315 post-build input checks

After the preliminary private wheel build, the VPS Cargo and rustc binary
SHA-256 values matched the pinned FDEC-313 toolchain values. The hash-checked
FDEC-267 verifier checked the pinned llama.cpp working tree and reported
4,607 tracked files matched. A recursive content comparison of the copied
FDEC-315 Cargo registry with the prior FDEC-032 wheel registry returned zero.
The public source archive inventory and selected lineage were checked as
recorded in the task's other evidence.

These are post-build observations on the same trusted VPS. They do not prove
that the inputs were unchanged at every instant during the earlier build, nor
independently authenticate the host, registry, Python packaging tools or system
compiler. The previously recorded process-bound build-isolation gap also
remains. Do not treat this evidence as a reproducible build, actual model
admission or a substitute for checking each selected inference case.
