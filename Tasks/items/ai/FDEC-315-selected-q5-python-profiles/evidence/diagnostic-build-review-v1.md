# FDEC-315 paired diagnostic build preparation

An independent read-only reviewer identified three issues in an initial build
launcher: the Cargo working directory was not fixed, helper bytes were not
checked before execution, and both variants would share pre-extracted Cargo
sources. The revised launcher fixes its working directory to the verified
source tree, uses a pinned minimal isolation helper before private reads, and
loads subsequent helpers only after exact SHA-256 checks. It stages two
separate Cargo homes from the same lock-verified crate archives and index;
pre/post verification compares each staged registry with its own initial
summary. The selected model/guard chain and tool observations are checked on
both sides of the build. The shell and bootstrap must additionally be compared
to their published local bytes before unit launch.

Python, maturin and system compiler tools are observed and compared before and
after; their identities are not an independent attestation of the host. The
diagnostic wheels must remain private. Their actual extension contents, native
flags, runtime telemetry and negative/synthetic controls still require checks.
The reviewer shares this workspace and did not execute the revised launcher or
the model. Local overlay tests and Linux no-follow/bootstrap tests passed; the
Windows run skips POSIX-only and OpenSSL-dependent tests.
