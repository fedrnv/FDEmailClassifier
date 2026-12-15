# FDEC-050 verification and cleanup blocker

The exact staged candidate tree on published exclusive claim
`83270ce5b18de8c35e90b7404ebbfef09ba72d96` was
`61bea0cc69c8c59262a822088a14b656312ca7ae`. Its source is staged in
`C:/GitHub/fdec050-build`. The original claim binds the immutable task,
governing sources, and upstream 5.6 identity. Verification used the manual
gpt-6.2-sol session with enabled Windows Administrator rights.

## Focused acceptance

| Criterion | Local command or check | Outcome |
| --- | --- | --- |
| AC-01 | `actionlint -shellcheck= -pyflakes= .github/workflows/build.yml` | PASS. Version 1.7.11, Windows archive SHA-256 `5414b7124a91f4b5abee62e5c9d84802237734f8d15b9b7032732a32c3ebffa3`. |
| AC-01 | `./scripts/validate_tasks/repository.ps1` | PASS, 209 records and hosted publication boundary on the final staged source. Reviewed the exact workflow, pinned actions, local package wrapper, CMake consumers, Cargo and maturin locks and config, and build script and its nested modules. All current runner and Python pins resolve in official upstream references. |
| AC-01 | `./scripts/build/package.ps1 -Target x86_64-pc-windows-msvc -Output <owned-temp>/final` | PASS on Windows Server 2025 x64, Rust/Cargo 1.98.0, MSVC 19.44.35230, CMake 3.31.6, CPython 3.13.17, and maturin 1.10.2. Built Rust core, FFI and SDK example, linked C and C++ consumers, built the wheel, and verified metadata, portable ZIP entries, license and notice inventory, and all three digests. |
| AC-01 | `cargo +1.98.0 build --locked --workspace --release --target x86_64-pc-windows-msvc --target-dir <owned-temp>/cargo` from the extracted SDK ZIP | PASS, including server and its embedded schema. The later final Windows run used identical SDK package inputs plus strict source inventory preflight. |
| AC-02 | `Assert-HostedBuildGraph` on synthetic workflow, wrapper, nested build input and implicit discovery mutations and repository entrypoint with an alternate index | PASS. Rejected automatic and extra workflows, changed package wrapper, CMake and nested Rust build input, staged-only extra workflow, staged implicit Cargo build script, and checkout/index mismatch. The normal entrypoint explicitly rejected the alternate-index mismatch. The live staged files and original bytes were restored. |
| AC-02 | Package wrapper with preexisting output and wrong native target | PASS. The existing sentinel was unchanged, and the mismatched target produced no output directory. |
| AC-01, AC-02 | `git diff --cached --check` and exact staged path review | PASS. |

The initial local MSBuild configure hit a long scratch path. Reducing the
generated directory length corrected it. The initial native ZIP inspection
exposed Windows backslashes in ZIP entries. Writing slash-separated entry
names corrected them. The final complete run and three checksums passed.
The Rust archive used tracked product inputs from the published claim revision,
and packaging used the staged scripts.

Final output SHA-256 values:

- Rust SDK ZIP `e3333c3d4176fa9aafa8dc7dc463e1c6e196036419f602fafebc2062ca3dfc90`
- C/C++ Windows ZIP `4f72710d350cb6142479845714f4e68c47dcee5105817837fb694484c744bce3`
- CPython 3.13 Windows wheel `c54436e7b8fbd752c7143e32508de00a725b143fd779c267ba744e33997a90b1`

Linux x64 and macOS arm64 received static graph and pin checks. This host
cannot start WSL because nested virtualization is unavailable and has no macOS
runner. The workflow pins CPython 3.12.10, whose downloads were checked for
all three runner axes. The local package uses CPython 3.13.17.
No hosted workflow was dispatched. Packages are runner-local. The D007
PyO3 distribution block remains in force. FDEC-056 and FDEC-057 remain the
targeted Epic gate and independent review.

## Cleanup blocker

Scoped Cargo clean removed the task-owned target outputs. Automatic command
approval rejected these separate disposal attempts before execution with
`blocked by policy`. Subsequent inspection was read-only. Exact retained paths:

| Path | Inspected contents |
| --- | --- |
| `C:/Users/Administrator/AppData/Local/Temp/2/fdec050-local-a6119018668c4e288967397523d26aa8` | 37 files, 177154 bytes of initial CMake and MSBuild scratch after Cargo cleanup. |
| `C:/Users/Administrator/AppData/Local/Temp/2/fdec050-policy-ad946092ebf048a8ab2959b3a1730002` | 32 files, 2065462 bytes in the separate upstream policy provenance clone. |
| `C:/Users/Administrator/AppData/Local/Temp/2/f50-0cpjep1i.pyv` | 2471 files, 207180126 bytes in local packages, extracted SDK, MSBuild outputs, virtual environments and auxiliary tools. |

The staged candidate remains in its registered checkout. The original owner
workspace and earlier rejected paths remain outside disposal scope.
Resume after the authorized owner removes the three retained roots or
supplies a valid recorded cleanup disposition. Verify their disposition
read-only, refresh main, reconcile the published owner and revalidate the
governing and input bytes, and match the nine staged files against the
candidate identities below. Publish the exact verified source, verified closure
and first closure request. Use ordinary Git removal for the task worktree after
its tip is reachable from authoritative main and it has no unique staged,
unstaged, untracked or ignored files.

## Staged source identities

- .github/workflows/build.yml ead8825df62a72e5d59cfab923ee889c77a1d1abb8b8110449c1605aed05de52
- scripts/build/CMakeLists.txt 487dc98ac080ab11a3914c251737f7c44dd5720af8739d8657409b0123dddae1
- scripts/build/README.md 82060e3ef0732b2091c875c7070838e56d7c47afe1a416b16dd02591347d61e0
- scripts/build/consumer.c 5b204faef2f17b287a5dab645974ba038c1f5dd5427c60acf74ec562c8065c75
- scripts/build/consumer.cpp d503be94c404b446fa8efba004f6fd735ff45b5f861eee00b7a1d2080aae05dd
- scripts/build/maturin.txt a3f6b4a3ec0d3b340903da1296757c00187ccfd243cc611a05a75ddfb6e019c3
- scripts/build/package.ps1 148352591fc6cb67219272436ed06f8690c1be4bd4a1066c4f16958421f57ea4
- scripts/build/workflow-policy.ps1 2e80a3cb83db67f5d83390da10e7a8b8eba5537eaba75ddfce87adcb3145b245
- scripts/validate_tasks/repository.ps1 cd5acadf6fafa318a34f6d520c4af4cf045aaa35740b90e1b7ae2f3c0fadae2c
