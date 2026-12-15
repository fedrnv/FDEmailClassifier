# FDEC-046 compatibility verification and cleanup blocker

The published claim `aafd452be21768134cfccdeffafdb16bef2906b6` supplied
the product source and exact base for testing. The three scoped test and documentation files are staged in tested tree
`9cbf81b2472380406082ecef7741576ab19b4c0c` in `C:/GitHub/fdec046-isolated`.
The tested source is unpublished.
The manual FDTasks 5.13 policy is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The native repository validator retains its pinned 5.6 qualification.

## AC-01. Public contracts and standalone integration

- Windows x64 MSVC, Windows 10.0.26100 on AMD EPYC-Milan with four cores
  and eight logical processors. Rust and Cargo 1.98.0, Clang and clang-cl
  21.1.6, llvm-readobj, CPython 3.13.17 and isolated maturin 1.10.2.
  All Rust builds used the respective locked offline inputs.
- The scoped Windows runner checked the generated C header, nine ordinary DLL
  export names and ten synthetic DLL export names. The extra symbol was
  `fdec_test_v1_session_create`. C11 and C++17 binaries were compiled and linked
  once against the D005 fixture DLL's import library and headers at
  `d11304da0463c5e800c472a43421b863a2757cf2`. Both ran classify and cancel before
  and after the current fixture DLL replaced the historical DLL. The current
  library preserved all fixture observations and the client binaries were
  unchanged. Four strict core schema tests passed.
- The fresh candidate synthetic wheel SHA-256 was
  `a981f3a86324a395e037fe9c4bcd8cf63923da711a3148452429c023e28dc2a7`.
  The existing `tests/conformance/run.py --wheel <candidate-wheel>` runner
  installed that wheel in its isolated environment and exercised complete
  JSON, invalid settings, missing body, cancellation and recovery through
  Rust, C, C++ and Python. The maturin distribution was verified against
  the published Windows AMD64 digest before isolation and installation.
  [Official maturin 1.10.2 distribution](https://pypi.org/project/maturin/1.10.2/#files)
- The exact Windows D006 command was
  `powershell -NoProfile -File scripts/d006-service-gate.ps1 -Candidate aafd452be21768134cfccdeffafdb16bef2906b6 -Scratch <owned-empty-directory>`.
  All five server tests and the independent HTTP example test passed.
  These exercised served v1 schemas, real synthetic requests, validation,
  rejection and recovery, and the standalone 503 path. The OpenAPI baseline
  was `4dee04f7b21a8b66e21568268ff47684a38c9160`. The tested product and
  REST gate inputs are byte-identical in the staged implementation.
- The final `bash tests/compatibility/verify-linux.sh` passed in Ubuntu
  24.04 WSL2 x86_64 with Rust/Cargo 1.98.0 and GNU C/C++ 13.3.0. The historical
  C11 and C++17 ELF binaries linked against the old D005 shared object and
  produced byte-identical classify and cancel output after its replacement
  with the current shared object. The current generated C header also passed.
  The Windows Git bridge read the immutable SDK archive from mounted Git
  metadata. The native Linux build used owned ext4 targets and a disposable
  copy of cached registry archives and index data.

Both platform checks ran without FDFiles, user mail, external inference,
model weights or a release. The Linux Docker/Compose phase, macOS, ARM, GPU
and actual-model or distribution behavior were outside the verified matrix.

## AC-02. Failure and preservation

- `verify-windows.ps1 -Scratch <owned-empty-directory> -ContractsOnly`
  rejected an ABI handle width change, removal of an accepted JSON topic
  and movement of the REST endpoint under the same v1 contract. Each negative
  used the candidate gate with a scratch copy. The accepted file hash stayed
  unchanged and the ordinary check passed again.
- The runtime adapters rejected invalid attempts and missing input, then
  returned the same complete valid result on the same live session.
  Cancellation returned the expected error in a separate fixture process.

The first Windows draft exposed an artifact-selection error when the
default-feature header generator replaced the synthetic DLL in the same
Cargo target. The export gate reported failure. The corrected generator
uses the synthetic feature in both runners. The final Windows runtime
stages were rerun with the directly affected artifacts rebuilt and the
previously checked immutable baseline source, pinned inputs and owned
target reused. The final contract-only entry point also passed. Linux
initially encountered mounted Git and shared-cache waits. A draft Bash
execution interrupted by editing its source was discarded. The final
script passed `bash -n` and ran from the beginning with its own Cargo cache.
The first public tool transfer failed digest verification. A separate bounded
HTTPS transfer produced the official digest before use.

The staged implementation diff and production repository validator passed.
The Windows Cargo targets, D006 and conformance temporary directories, Linux
builds and disposable native Cargo cache were cleaned with their owning
lifetimes or scoped Cargo clean commands. Automatic command review blocked
the command containing guarded recursive removal of the two remaining owned
Windows temporary roots and source publication. No part of that command ran.
The blocked targets are `C:/GitHub/fdec046-windows` and
`C:/GitHub/fdec046-tools`. The current staged source and original worktrees
are preserved.

After authorized cleanup of both paths, verify absence, refresh the
published stream, and revalidate the claim, rules and staged source before
reusing the checks. The staged file SHA-256 values are:

- `docs/compatibility/README.md` 175fd429f993bc58143018b6625a51f80091825294fbe7be1c0047f1129e3cb1
- `tests/compatibility/verify-linux.sh` 560c338d6c30bbc1b490bef646537367ee195a04661d3ea3aab76c7a504db640
- `tests/compatibility/verify-windows.ps1` 48a6d19a23aeb7f96c424989324256dd1bcbbecb4eb6c37b560a9b6ebd6f1ca7
