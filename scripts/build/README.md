# Manual development build

The **Build development packages** workflow accepts manual dispatches on
`main`. Its three GitHub-hosted jobs use Ubuntu 24.04 x64, Windows Server
2022 x64, and macOS 15 arm64. The workflow pins checkout and Python setup
to reviewed commits, uses read-only repository access, and disables
persistent checkout credentials. It uses no dispatch inputs.

Each job uses Rust 1.98.0 and checked-in Cargo lockfiles to compile the
Rust core, FFI libraries, and Rust SDK example with default features.
CMake compiles and links minimal C and C++ consumers against the FFI
library. The consumers and Rust example are never run by the workflow.
CPython 3.12.10 and maturin 1.10.2 build the wheel in a separate virtual
environment using the Python binding lockfile. The maturin wheel must
match a checked-in package hash. Linux wheels use a native Linux tag.

## Package outputs

- `fdemailclassifier-rust-sdk.zip` contains the Cargo workspace manifests,
  locked SDK sources, compile-time inputs, and license materials. Build
  from its extracted workspace with
  `cargo +1.98.0 build --locked -p fdemailclassifier-example`.
- `fdemailclassifier-c-cpp-<target>.zip` contains shared and static FFI
  libraries, the Windows import library on Windows, C and C++ headers,
  and license and notice files.
- `python/` contains the development CPython wheel.
- `SHA256SUMS` records SHA-256 digests of the three archives.

GitHub jobs leave these outputs in runner-local storage. The workflow has
no upload, release, registry, deployment, or FDUpdate step. The D007
review blocks Python distribution because of the recorded PyO3 advisories.
A successful matrix build supplies no release clearance. The Rust SDK
archive preserves development manifests for use as a workspace.

## Local build and graph review

From a clean source checkout, provide Git, Rust 1.98.0, Python 3.12,
PowerShell, CMake 3.20 or newer, and the platform C/C++ toolchain
(Visual Studio 2022 on Windows). Use an existing temporary parent and a
new output path. Keep the parent path short on Windows.

```powershell
./scripts/build/package.ps1 -Target x86_64-pc-windows-msvc -Output <new-path>
```

Other target values are `x86_64-unknown-linux-gnu` and
`aarch64-apple-darwin`. The output directory appears after all packages
and digests exist. The script prints the intermediate directory so a
local operator can inspect or remove it after the build.

`scripts/validate_tasks/repository.ps1` checks the one reviewed hosted
command graph. The review covers the workflow and pinned actions, the
package wrapper, CMake consumers, Cargo and maturin configuration,
and executable build-script inputs. It also checks for implicit
repository-local tool configuration and new Cargo build scripts.
Changes to the reviewed graph require local inspection of all affected
commands and updated graph identities. Run the normal repository
validator and verify that an automatic trigger, an additional workflow,
or a changed nested build input is rejected before publishing the change.

- [GitHub manual triggers](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)
- [GitHub runner labels and architectures](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job#choosing-github-hosted-runners)
- [GitHub artifact access](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)
- [Maturin wheel platform tags](https://www.maturin.rs/distribution.html)
- [D007 independent review](../../Tasks/epics/FDEC-EPIC-D007/reviews/R001/RESULT.md)
