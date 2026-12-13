# FDEC-023 preprocessing verification

The Codex claim was resumed on published main at 86b2f3de466ec2a07e2a37cd636263ec12fac55c. D004
is Active and its D003 dependency is Done at 23d3ee1c5f0633a6b1b2c923eb63b18f784ad7d6
after the authorized synthetic gate and independent review. The item has no item
dependencies. Preprocessing was implemented in 4b33d7054fab78a7db1f9b7f2ce5bbb34909ae9b.
This closure adds a focused regression test for byte-exact raw MIME rejection and
privacy-safe diagnostics. Production APIs and preprocessing logic are unchanged.

- Tested source tree before task records: 756db805c86d5016475ba8b94d050e72d10095b6.
- Changed test file, canonical SHA-256: 9306a1085489850183f57b3ad62ff6ad7ffc3c9fbcf02314e7f075544f30adb1.
- Governing FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
- Exact checkout rule sources and prior fixture inputs are bound by
  evidence/readiness-resume-v2.json, SHA-256 fb576aa784f633c2fc91ed9bb1e7d1ebd870810a01de81315331ae178dae6f0d.
- Windows x86-64 MSVC, elevated administrator, Rust and Cargo 1.98.0,
  CPython 3.14.5 and Unicode 16.0.0. Cargo used the existing repository target cache
  with CARGO_NET_OFFLINE=true. Inputs consist solely of synthetic fixtures.

| Criterion | Local check | Result |
| --- | --- | --- |
| AC-01, AC-02 | cargo test --locked -p fdemailclassifier-core email::tests -- --nocapture | PASS, 9 tests. Covered MIME alternatives, HTML including unclosed script, literal plain text, UTF-8/Shift-JIS, transfer decoding, whitespace/NFC, Unicode-safe truncation, duplicate headers, malformed input, fixed and caller-defined limits, attachment and nested-message exclusion. Exact raw MIME byte limit was accepted, one byte over was rejected, and invalid input returned static Display and Debug diagnostics. |
| AC-01 | py -3.14 -B Tasks/items/foundation/FDEC-023-email-preprocessing-and-limits/evidence/verify-training-parity.py | PASS, four shared synthetic normalization fixtures against the accepted Python normalizer. |
| AC-02 | Scan the complete captured Rust command output for the two synthetic source markers; inspect preprocessing for diagnostic, filesystem, network or process hooks | PASS, neither source marker appeared. The module has no such hooks, and its content-bearing return type exposes no Debug implementation. |
| Patch integrity | rustfmt --edition 2024 --check crates/core/src/email/tests.rs; git diff --check | PASS. |

Captured Rust command output SHA-256: 0eec64c473a6b8ef6aadf317951d757e8194a27fd4529bccdec27d51c2e305d7. Earlier checkpoint results
document historical Windows and Linux coverage. Current acceptance uses the
focused Windows rerun because Cargo.lock and direct crate inputs changed.
No actual model or data, CUDA or hosted verification was involved. D004's
integration gate and independent review apply to its integrated candidate.
The disposable worktree and local Rust output capture are scheduled for removal
after publication readback. The existing reusable Cargo target cache is retained.
