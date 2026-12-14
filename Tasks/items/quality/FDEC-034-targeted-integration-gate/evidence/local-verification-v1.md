# FDEC-034 D005 targeted integration verification

Frozen published candidate `d11304da0463c5e800c472a43421b863a2757cf2` and Git tree `b7771b15bbccb0aecd306a50696a05f6ad182e40`.
Manual FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and
repository-rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. The [development contract](../../../../../DEVELOPMENT.md)
points to task verification; the scoped [gate procedure](../../../../../docs/verification/d005-sdk-abi-gate.md)
records the replay requirements and command.

The local host was Windows Server 2025 x64 build 26100 with CPython 3.13.17,
Rust and Cargo 1.98.0, and clang/clang-cl 21.1.6 targeting x86-64 MSVC.
The archive was read in local Ubuntu 24.04 WSL. The checkout uses LF and
the dependency cache was offline. The gate exited zero. An initial invocation stopped at wheel path resolution; both exact wheel files were in each mode's nested `wheels` directory. The completed run used the same candidate and the corrected paths.

```powershell
$wheelRoot = 'C:/GitHub/fdec032-wheel-verification-20261214'
$wheelName = 'fdemailclassifier-0.0.0-cp313-cp313-win_amd64.whl'
py -3.13 -I -B tests/conformance/d005_gate.py --candidate d11304da0463c5e800c472a43421b863a2757cf2 `
    --ordinary-wheel "$wheelRoot/ordinary/wheels/$wheelName" `
    --synthetic-wheel "$wheelRoot/synthetic/wheels/$wheelName" `
    --wsl-rust-archive '/root/.fdec323-owned.PnhlLog6/published/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz'
```

## AC-01

- The gate ran `py -3.13 -I -B tests/conformance/run.py --wheel <exact-synthetic-wheel>`.
  Cargo built the real FFI DLL with `cargo build --offline --locked -p fdemailclassifier-ffi --lib --features synthetic-fixtures`.
  Rust, C11 and C++17 consumers compiled with warnings denied. Python loaded
  the package and extension from a fresh offline wheel installation. All four
  adapters produced the complete same v1 classification, including
  finance, urgent, spam flagged, phishing clear, malware unknown and reply.
  Four SDKs ran, with zero skips.
- `powershell.exe -NoProfile -File examples/c/verify.ps1` and
  `powershell.exe -NoProfile -File examples/cpp/verify.ps1` passed with
  `CARGO_NET_OFFLINE=true` and one task-owned temporary target. These
  verified the generated header, ABI layout and revision, linked C11 and
  C++17 calls, result length/copy/free, request and session lifetime,
  move/unwind behavior, quota recovery, cancellation and synthetic export
  exclusion in the default C interface.
- The ordinary and synthetic wheels matched their accepted FDEC-032
  SHA-256 values `2a3f971e838c5ed538d47590eb595704ce71449fde73a5d10f98fff92f88a7ec`
  and `d6a87380477a5bd751072bf38a837e91f973650e29e9dc64cb2f8377e3c7e84d`.
  Their source inputs are unchanged from `549533121ce1b26cb6494c1a7ec8240f4090c47d`
  under the exact Git diff in the runner. Both had one native extension,
  a typing marker, a parseable native stub and no model weights. Two
  installed ordinary tests and four installed synthetic tests passed
  without skips. The ordinary wheel omitted synthetic fixture exports.
- The Linux x86_64 source archive matched FDEC-323's accepted SHA-256
  `5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`, source
  `9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08`. The gate read
  the archive in memory, checked all 154 manifest entries and matched
  152 source payloads byte for byte to the candidate Git blobs. The other
  two manifest entries are generated package documentation and build
  inputs. The assembly script is identical at the two revisions. FDEC-323's
  published native CPU consumer and synthetic request evidence remains
  applicable to these exact inputs.

## AC-02

Invalid attempts and an empty body yielded the expected Rust
`InvalidSettings`/`EmptyBody`, C and C++ status 4/3, and Python
`InvalidInputError`. Every adapter returned the same full classification
after each rejection. Cancellation produced Rust `Cancelled`, C and C++
status 8, and Python `CancelledError`. C consumers checked output
preservation through typed failures. Both wheels refused unadmitted
models. The synthetic wheel additionally passed one-shot completion,
active cross-thread cancellation and fixed-input rejection. A corrupted
in-memory copy of the archive NOTICE mismatched the accepted manifest
while the retained archive stayed read-only.

The gate used only its owned temporary builds and virtual environments;
the runner and child removed them before reporting PASS. The retained wheels,
Rust source archive and original workspace files were preserved. Exact build
and use evidence is local and synthetic. An independent D005 review is tracked
as FDEC-035.
