# FDEC-050 verification of the published build matrix

Published source is 48adb6d6929f44a2e51a0e1648af41cf0fe6d1d2 and exact tested
candidate tree is 2a3bef20d33ff60314a06ff74488fbad97c5c731.
The current task base was 41b82385c7c930ae46105d76bcc89ee83f0ff16c.
Policy SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256 is d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
The task owner used the manual gpt-6.2-sol session with enabled Windows
Administrator rights, Windows PowerShell 5.1, Git 2.45.1.windows.1,
and an isolated LF checkout.

## AC-01

- Reviewed the workflow's sole manual trigger, main-ref guard, three runner
  axes, pinned checkout and Python actions, read-only permissions, and
  runner-local output. Traced only Rust installation, locked Rust
  compilation, CMake configuration and C/C++ linking, Git SDK archiving,
  hash-pinned maturin installation, locked wheel compilation, archive
  construction and digest output. The default Cargo feature set leaves
  optional native-runtime build branches disabled. CMake does not execute
  the resulting consumers. The reviewed graph has no test, release, upload,
  deployment or FDUpdate stage.
- Reused the recorded actionlint 1.7.11 PASS and upstream axis and pin review
  in verification-cleanup-blocker-v1.md. The eight retained workflow/build
  files match the recorded raw bytes, and every hashed
  manifest, build script, nested build input and consumer header matches
  its reviewed identity. The repository diff adds only the graph admission
  hunk and preserves the published replay and chronology code. The current
  canonical scripts/validate_tasks/repository.ps1 passed with 221 records.
- Rebuilt the current Rust and Python source with
  scripts/build/package.ps1 -Target x86_64-pc-windows-msvc -Output <owned>/package.
  Windows Server 2025 x64, Rust/Cargo 1.98.0, MSVC 19.44.35230,
  CMake 3.31.6-msvc6, CPython 3.13.17, and maturin 1.10.2. The core,
  FFI library and SDK example compiled. CMake linked the C and C++
  consumers in the Release configuration. Verified portable archive
  entry names, expected SDK and C/C++ inventories, wheel metadata and
  native payload, and all three SHA-256 digests. CMake reported that the
  single-config build type setting was unused by the Visual Studio
  generator. MSBuild reported that its disposable scratch location is
  unsuitable for incremental output reuse.
- The extracted Rust SDK workspace passed
  cargo +1.98.0 build --locked --workspace --release --target
  x86_64-pc-windows-msvc --target-dir <owned-cargo>, including the server
  and embedded schema. The source archive was generated from the same
  tracked product inputs on the resumption base. The tested index changes
  only the workflow/build paths and validator, outside the archive inputs.

Exact package digests:

- Rust SDK ZIP 117d28e165a1d29cd60bdccc4bb774c4e54e3d9132fa4cf0224cd917ac08bd84
- Windows C/C++ ZIP 43f093de86ce100835a07acbdefc08eca9c2545836432571129fb01336da873e
- Windows CPython 3.13 wheel 33d3333e6710367ed521e8eaae0838694bb308500561d77726b86901db4b7b5d

Linux x64 and macOS arm64 received static graph and pin checks. CPython
3.12.10 is the workflow pin, and CPython 3.13.17 was available for the
Windows development build. No hosted workflow was dispatched. The D007
Python distribution block applies to these development outputs. FDEC-056
and FDEC-057 remain the separate D008 gate and independent review.

## AC-02

- Ran Assert-HostedBuildGraph on an isolated Git fixture. Rejected an
  automatic trigger, changed package wrapper, changed CMake and nested
  Rust build inputs, extra workflow in the checkout and in the index,
  and an indexed implicit Cargo build script. Rechecked the fixture's
  baseline index and every original working byte after restoring it.
- Invoked the canonical repository validator with an isolated alternate
  index missing the workflow entry. It rejected the mismatch and the
  actual index digest was unchanged.
- The package wrapper rejected a synthetic preexisting output directory
  and preserved its sole sentinel byte-for-byte. It rejected a wrong Rust
  host without creating the requested output.
- git diff --cached --check passed. Review confirmed the nine staged paths
  and exact retained graph integration hunk.

The owner removed the three historical scratch roots, which were confirmed
absent read-only before resumption. This turn's two managed scratch fixtures
were absent after their checks and before source publication. No model or
private data entered the packages. Git publication was limited to the
task's reviewed source and append-only records.
