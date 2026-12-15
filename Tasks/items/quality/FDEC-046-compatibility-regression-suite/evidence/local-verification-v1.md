# FDEC-046 local verification

The Windows x64 MSVC and Ubuntu 24.04 WSL2 x86_64 focused checks passed for
AC-01 and AC-02. The [original verification](cleanup-blocker-v1.md) records
the commands, toolchains, fixtures, corrected failures and observed results.
The positive checks covered the stable C ABI, historical C11 and C++17
binaries before and after a library upgrade, strict JSON, and SDK and HTTP
integration without FDFiles. The negative checks rejected incompatible v1
ABI, classification schema and OpenAPI changes, and invalid runtime inputs.
They preserved the original contract files and a usable live session.

The compatibility implementation is published at `de0b3adc6f6d61b3a82859c30b377ec42b4d333d`. Its three
file hashes match the tested tree `9cbf81b2472380406082ecef7741576ab19b4c0c` exactly. The task,
rules, frozen inputs and historical baseline commits were revalidated.
The intervening FDEC-047 commits added separate supply-chain documentation,
scripts and task records. They did not change any FDEC-046 build, test or
runtime inputs. The compatibility checks were reused.

The owner removed the two Windows scratch roots named in the blocker.
Their absence was verified before resumption and closure. Previously cleaned
scoped builds and temporary fixtures remain outside the published result.
The clean isolated Git worktree is scheduled for removal after published
readback. The independent integrated review belongs to Epic D007.

The verified matrix excludes macOS, ARM, GPU, actual-model and distribution
behavior and the Linux Docker and Compose phase.
