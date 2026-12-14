# FDEC-033 cross-language conformance acceptance

## Candidate and environment

- Source commit `61dde01d7c7bc0a4126ce65edea6b5995964f80c`, Git tree `196f4451fc7a6db95d90b3d5cc6ab954a757f38f`.
- Published claim `1c36b280bed509306f4bf259efb12f90b78c86b3`, FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. Applicable rule files match the published readiness snapshot.
- Local Windows Server 2025 x64 build 26100, Rust 1.98.0 (`88d9e12ae178fab0fb5cc050a94da85685d449ea`), Cargo 1.98.0, Clang and clang-cl 21.1.6 targeting x86-64 MSVC, CPython 3.13.17, and cached locked Cargo dependencies. The LF detached checkout preserves canonical evidence and the existing raw-harness validation.
- Reused the FDEC-032 test-only Windows wheel `fdemailclassifier-0.0.0-cp313-cp313-win_amd64.whl` after verifying SHA-256 `d6a87380477a5bd751072bf38a837e91f973650e29e9dc64cb2f8377e3c7e84d`. `git diff --exit-code 549533121ce1b26cb6494c1a7ec8240f4090c47d 61dde01d7c7bc0a4126ce65edea6b5995964f80c -- bindings/python crates rust-toolchain.toml Cargo.toml Cargo.lock` passed. The runner installed the wheel offline into a fresh environment and verified the Python package and native extension loaded from that installation.

## Local verification

Ran `py -3.13 -I -B tests/conformance/run.py --wheel <verified-wheel-file>` on the exact candidate. The runner built the fixture DLL with `cargo build --offline --locked -p fdemailclassifier-ffi --lib --features synthetic-fixtures`, compiled the typed Rust caller with Rust 2024 and warnings denied, and linked separate C11 and C++17 consumers with warnings denied. It ran the Python classifier from the installed wheel and executed the recovery and cancellation scenarios through all four real SDKs. Exit 0, four adapters passed, zero skips.

**AC-01 PASS.** Every original and recovery response matched the entire normalized v1 classification, with JSON object order ignored and array order preserved.

```json
{"schema_version":"1","status":"classified","topics":["finance"],"priority":"urgent","security":{"spam":"flagged","phishing":"clear","malware":"unknown"},"suggested_action":"reply"}
```

All adapters exercised the fixed `Synthetic subject` and `Synthetic body` worker. Rust uses the feature-gated fixed-input session and the public typed result request. C uses the versioned ABI, C++ uses its public RAII wrapper, and Python uses the public classifier and request after test-only native session construction. Rust verifies the field and settings failures at the public SDK pre-submission boundary, since its fixture owns the input. The other three exercise failures through session submission.

| Scenario | Rust | C | C++ | Python |
| --- | --- | --- | --- | --- |
| Zero attempts | `InvalidSettings` | `FDEC_INVALID_LIMITS` (4) | `Error` with 4 | `InvalidInputError` |
| Empty body | `EmptyBody` | `FDEC_INVALID_INPUT` (3) | `Error` with 3 | `InvalidInputError` |
| Cancelled blocked request | `Cancelled` | `FDEC_CANCELLED` (8) | `Error` with 8 | `CancelledError` |

**AC-02 PASS.** Zero attempts and absent body content were rejected without classification. C additionally checked that rejection zeroed its request output handle and that cancellation zeroed its result output handle. Each adapter reproduced the complete valid response after each negative in the original successful session. The preliminary runner started a blocked worker beside the live worker and hit the synthetic reservation limit. The corrected runner isolates cancellation in a separate process consistent with the C/C++ SDK smoke checks. The complete corrected run passed.

Also ran `rustfmt --check --edition 2024 tests/conformance/probe.rs`, `git diff --cached --check`, and the repository validator before source publication. A direct comparator check rejected a substituted error code, a missing nested schema member, and a duplicate JSON key.

Only local test code and documentation were added. The DLL, executables, Cargo target, and fresh wheel installation were scoped to the run's temporary directory, which the runner removed. Readback confirmed no task-owned temporary conformance directories remained. Scope covers the deterministic Windows x64 software fixture. Production admission, real mail, trained weights, releases, and the development Epic's independent review are governed separately.
