# Public compatibility regression

Run the local checks below from the repository root with its pinned Rust
toolchain and the locked dependencies already cached. The tests use fixed
synthetic inputs, independently built consumers and numeric loopback. They
work without FDFiles, a model, real mail or an external inference service.

## Version gate

The accepted [D005 SDK baseline](../../Tasks/epics/FDEC-EPIC-D005/evidence/closure-R001.json)
pins the C ABI declarations and classification schema at
`d11304da0463c5e800c472a43421b863a2757cf2`. The accepted
[D006 REST baseline](../../Tasks/epics/FDEC-EPIC-D006/evidence/closure-R001.json)
pins OpenAPI at `4dee04f7b21a8b66e21568268ff47684a38c9160`. Keep both commits
available in the local Git history.

The Windows gate compares the candidate files to the accepted v1 Git blobs.
The C header includes the handle and status widths, numeric statuses and
function declarations. The gate checks both the generated header and the
export sets of the ordinary and synthetic DLLs. The JSON checks pin the
strict response schema and the OpenAPI contract. The exact-file comparison
is deliberately conservative. Review even an additive or editorial change
through the public contract's version process before changing a baseline.
An incompatible public change requires preserving existing v1 consumers
and a separately reviewed version transition. Apply the project's stable
ABI rule and [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
to the public version. The current workspace package version is an internal
development coordinate. It does not override the versioned contracts.

The negative checks reduce the ABI handle width, replace a classification
topic and move a REST endpoint in scratch copies. The same guard used for the
candidate rejects each edit. The original files are hashed and rechecked.
The runtime adapters also verify that rejected requests leave the session
usable.

## Windows x64 MSVC

Use Windows PowerShell, CPython 3.13, Clang and clang-cl with the MSVC toolchain
and Windows SDK, llvm-readobj, and maturin 1.10.2. Create and manage two empty
scratch directories outside the checkout. Run these commands from a clean
checkout of the candidate.

```powershell
powershell -NoProfile -File scripts/d006-service-gate.ps1 -Candidate $candidate -Scratch $restScratch
powershell -NoProfile -File tests/compatibility/verify-windows.ps1 -Scratch $sdkScratch -Maturin $maturin
```

Use `-ContractsOnly` in place of `-Maturin $maturin` to run just the pinned
contract and negative checks.

D006 checks the served JSON schemas, valid and invalid loopback requests,
recovery, and the independent HTTP example against the synthetic service and
the standalone service's unavailable-model response. Its
[local instructions](../verification/d006-service-gate.md) describe the
loopback requirements.

The SDK gate compiles C11 and C++17 consumers with D005 sources and headers,
links against the D005 import library, and runs each binary before and after
replacing the DLL in the consumer directory. It compares all result and
error observations. It runs the core strict schema tests and the existing
[D005 conformance runner](../../tests/conformance/README.md) with a fresh
candidate synthetic wheel. That runner checks complete Rust, C, C++ and
Python results and synchronous and cancellation error identities.

Run `cargo clean --offline --target-dir <target-directory>` on the owned
Cargo directories under the scratch roots after the check. The SDK gate's
directories are `old-target`, `target`, `ordinary-target` and `wheel-target`.
The REST gate uses `target`. Dispose of the remaining scratch files with
their caller-owned directories. The conformance runner manages its own
temporary build and wheel-install environment.

## Linux x86_64 GNU

Run with a native Rust 1.98.0 GNU toolchain, GCC-compatible C11 and C++17
compilers, Git, Bash and tar.

```sh
bash tests/compatibility/verify-linux.sh
```

The check builds the accepted and candidate shared objects offline and
compares the output of the historical C and C++ binaries before and after
replacement. It uses a fresh temporary directory and removes its generated
files when it exits. Use a normal Linux checkout or expose the appropriate
Git metadata explicitly if a Windows-created worktree is mounted in WSL.

For Linux amd64 container deployment, see the separate
[D006 image and Compose procedure](../verification/d006-service-gate.md).
Native Linux SDK coverage and Windows loopback coverage do not constitute a
rerun of the container phase. This suite makes no macOS, ARM, GPU, actual-model
or distribution claim.
