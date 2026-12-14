# FDEC-030 stable C ABI verification

Publication base: 27621a928b0683fd592b770be03a4cf50868a4c1. Tested source tree before task metadata: 8300d581a03e8efc5cfb61b079f4c5564b668bf4.
Manual FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.

Windows x86_64-pc-windows-msvc, Rust 1.98.0 (88d9e12ae), Cargo 1.98.0 (797e8a9bc), Clang 21.1.6 targeting x86_64-unknown-windows-msvc, locked Cargo workspace. Inputs are the fixed synthetic subject/body and corresponding MIME or synthetic invalid data. D004 is Done under its synthetic development authorization, and FDEC-029 is Done. Core crate source changed after the initial ABI software checkpoint, so the focused Rust and C checks were run again on the current source.

## AC-01 and AC-02

- PASS: `cargo test --locked -p fdemailclassifier-ffi --features synthetic-fixtures -- --test-threads=1`. Six ABI tests, one negative generator test and the host-bridge compile doctest. Checks include exact JSON through the Rust schema, MIME/decoded fields, output preservation, handle ownership, quota recovery, cancellation while a request is being waited on, panic containment and rejection of simulated inherited process identity before registry locking.
- PASS: `cargo test --locked -p fdemailclassifier-ffi --no-default-features -- --test-threads=1`. Three default-boundary tests, one negative generator test and the host-bridge compile doctest.
- PASS: `powershell -NoProfile -File examples/c/verify.ps1`. The script verified the exact generated header, built and linked the synthetic and normal DLLs to C11 consumers with Clang warnings treated as errors, and ran all four C scenarios. The consumers verified ABI revision 1, 64-bit handle and 32-bit status layout, static error text, typed failure and output preservation, decoded/MIME input, result length/copy/free, cancellation and the 128-request quota. The normal DLL's fixture constructor was absent.
- PASS: `cargo test --locked -p fdemailclassifier-ffi --no-default-features --doc` and `cargo test --locked -p fdemailclassifier-ffi --features synthetic-fixtures --doc`. Each mode passed the positive typed host transfer and the new E0308 compile-fail case for a path passed in place of a selected runtime. The README corrects the D004 prerequisite status and supplies the regression example. The generated header, Rust export source and C consumer source match the checkpoint; the current linked DLL passed the consumer checks.
- PASS: `cargo clippy --locked -p fdemailclassifier-ffi --features synthetic-fixtures --all-targets -- -D warnings -A clippy::infallible_destructuring_match`, `cargo fmt -p fdemailclassifier-ffi -- --check` and `git diff --cached --check`. Clippy uses the prior command's one allowance for the unchanged Windows core conditional match.

The author inspected the scoped candidate. The process guard uses a simulated inherited identity in a Rust test. This item verifies the Windows software ABI and its typed admission boundary with synthetic data. Genuine model admission and rights, real mail or private data, CUDA and release remain outside scope. D005 integration and independent review remain separate tasks.

No disposable checkout was created. The reusable ignored Cargo output, existing untracked IDE state and FDEC-282 script, and previously denied cleanup targets were preserved.
