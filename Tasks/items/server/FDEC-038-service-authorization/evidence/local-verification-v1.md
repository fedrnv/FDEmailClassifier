# FDEC-038 local verification

Source 3189ccea42d6f92e931170ff3c4759dd03ff1774, tree 463291289350ebb5f0db8a90004e544ec2ad5f18. Exclusive claim 81f4dca4865dc7531da08d8ba613844a924925f0 was published
and read back. The owner-selected gpt-6.2-sol task ran under an enabled
Windows Administrator token using Rust and Cargo 1.98.0 on
x86_64-pc-windows-msvc, with synthetic-only fixtures on numeric loopback.

## Acceptance

- AC-01 and AC-02 passed with cargo test --locked -p fdemailclassifier-server
  (five tests). Real loopback requests succeeded on both configured classification
  routes. Missing, malformed, duplicate, comma-combined and wrong credentials
  returned the same redacted 401 and Bearer challenge. Query and cookie
  inputs did not confer authority. Cross-origin, same-origin and null Origin
  and preflight requests returned 403 without CORS access. Incomplete bodies
  using Expect: 100-continue received final denials without body extraction.
  Rejected requests did not reach the scheduler or the synthetic backend.
- Both classification routes shared the 32-request burst. At saturation both
  returned redacted 429 with Retry-After: 1. A deterministic 100 ms monotonic
  increment allowed one batch and the single route stayed throttled. Malformed
  admitted requests consumed rate admission but left the scheduler untouched.
  Existing size limits, metadata routes and schema, bounded jobs, SDK grant
  rechecks in the synthetic routing fixture, and atomic batch behavior passed.
  Gate construction rejects absent configuration and the validated credential
  constructor rejects invalid format with static errors. The public serve
  path constructs the gate before binding. The standalone command remains
  metadata-only and classification posts there return 503 before body parsing.
- The first compile caught a closure argument inferred as &String in the new
  test. The annotation was corrected and the focused suite passed on the
  corrected candidate. The following focused checks passed.
  - rustfmt --check --edition 2024 crates/server/src/lib.rs crates/server/src/main.rs
  - cargo clippy --locked -p fdemailclassifier-server --all-targets --no-deps -- -D warnings
  - git -c core.autocrlf=false diff --cached --check
  - powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root C:/GitHub/fdec038-isolated
    checked all 208 records under the repository's native compatibility baseline.
- cargo tree --locked -p fdemailclassifier-server --depth 1 and structural
  comparison of the lock files identified only server direct edges to existing
  sha2 0.10.9 and subtle 2.6.1. No package version or checksum changed.
  The candidate Cargo.lock SHA-256 is
  75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182.
- Cargo-deny 0.22.3 executable SHA-256
  634edbb3b40146edad493c73167f40d39f83635488282b2ee16ce122119b2552
  matched the official archive bytes with SHA-256
  244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c.
  cargo deny --locked --manifest-path Cargo.toml --config deny.toml check licenses
  passed with the existing unmatched Python-only exception warning.
  The same command with check advisories exited 1 for the existing
  RUSTSEC-2026-0620 Dalek 4.1.3 vulnerability. This affected backend requires
  nightly. The stable local build emitted the 64-bit and simd cfgs without
  nightly or AVX-512. Distribution qualification is outside this result.
  [Official RustSec advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html).

## Cleanup and limits

Both managed build lifetimes ended, and the synthetic sockets exited with
their tests. The published implementation worktree was verified clean and
removed through Git before this closure. The initial closure validation used
an 8.3 temporary path, which the native validator did not resolve consistently.
The closure rerun uses its canonical absolute root. Closure publication uses a managed
temporary checkout. Earlier retained artifacts remain under their existing
owners and blockers. The service remains local plaintext HTTP. The D006
targeted integration gate and independent review remain required.
