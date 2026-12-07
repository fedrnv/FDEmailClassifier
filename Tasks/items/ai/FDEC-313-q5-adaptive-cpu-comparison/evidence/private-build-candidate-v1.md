# FDEC-313 paired diagnostic build candidate

This candidate adds a `build` profile to a new controller version. It prepares
separate default and private test targets from the same verified diagnostic
source. Both use the same offline Cargo features, CPU configuration and
lock-verified crate archives; only the private build receives the test-only
guard. The worker verifies source, protected provenance and guard before,
between and after the builds, checks that selected tuple markers appear only
in the private executable, and records native configuration and child status
in a root-private proof. It does not execute inference or release binaries.

Each compile has a 1200-second child deadline. The build unit has a 5400-second
outer limit, including input checks, two compiles, verification and teardown;
timeouts or failures preserve partial logs and targets for reconciliation.
Unit limits remain two CPUs, 9 GiB, no swap, 128 tasks, no core dumps and a
private network namespace. The exact candidate must first pass its own
same-manifest synthetic launcher test before any private build starts.

The host-side controller reads root-private preparation records, invented
corpus and guard to check retained proof consistency, and hashes declared
build artifacts and local system tools when reconciling. This trusted control
plane is outside the build unit's cgroup and network namespace; its I/O is not
part of the build-unit resource figures. The current source/provenance checks
are executed inside the isolated worker, not independently by this host-side
consistency check. The prior positive technical output manifest is pinned at
first observation as documented in `preparation-pin-v1.md`.

Local tests cover configuration, paired build orchestration, default/private
tuple separation, failed child retention, input and receipt binding, live
unit properties and reconciliation. The FDEC-313 source and offline registry
smokes passed separately on the VPS. Independent read-only review identified
and prompted full llama.cpp source checking, fresh Cargo homes, matching
offline index snapshots, exact native compile defines and receipt binding.
System compiler executable hashes are compared across the build, but their
subtools, headers and libraries are not a fully reproducible system toolchain.
This candidate is not yet a completed private build or a model-quality result.
