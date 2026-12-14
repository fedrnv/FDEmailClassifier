# D005 SDK and ABI targeted gate

Run from a clean Windows x64 checkout at the frozen published candidate. Use
the pinned Rust/Cargo toolchain, clang and clang-cl targeting MSVC, CPython
3.13, an offline Cargo cache, and the local Ubuntu 24.04 WSL distribution.

```powershell
py -3.13 -I -B tests/conformance/d005_gate.py --candidate <published-commit> `
    --ordinary-wheel <FDEC-032-ordinary-wheel> `
    --synthetic-wheel <FDEC-032-synthetic-wheel> `
    --wsl-rust-archive <FDEC-323-absolute-WSL-archive-path>
```

The runner checks the archived Rust SDK source against the frozen Git blobs and
verifies the package manifest and corruption boundary. The installed Python
checks exercise fixture exposure, one-shot request lifetime, cancellation and
unadmitted-input failure. The four-language runner compares the full result
and error recovery. Independent C11 and C++17 consumers check the generated
header, ABI and ownership behavior, including the default C boundary and
C++ unwinding. The checks use synthetic mail fixtures and local artifacts.
Temporary builds and Python environments are removed by their owning process.

The FDEC-032 and FDEC-323 verification records identify the exact retained
artifacts and cover their original builds. The gate verifies these inputs
in place and independently runs the direct SDK interactions on the candidate.
