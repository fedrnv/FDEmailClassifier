# FDEC-040 local verification and cleanup blocker

Published source: b8ba07d73be4505692bc5a1f4cb6da19206e22ea
Source tree: 7a888585de9c48e0aa37b9681eb2bf4a7dd7901c
Published claim: 83a5005bc94160bd8494f4754030c1ecdd4eaa20
Task SHA-256: 2f32c7161a7142e369b9c007a863a5d7ba948bd5079b1a9f79e827de081d6c94
FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
Readiness SHA-256: 2aefd82a1919500c719840961b87b1496839bf3921a83706212672cdaa085666
Executor: codex / gpt-6.2-sol. Environment: Windows x86-64 MSVC,
Rust 1.98.0, system curl 8.21.0.

## Acceptance checks

- AC-01 PASS. Run cargo test --locked --offline --manifest-path examples/http/Cargo.toml -- --test-threads=1.
  The compiled example sent a synthetic request to the fixed, numeric loopback
  route. The managed Axum fixture verified method, path, authorized bearer,
  content type, exact decoded JSON fields, quote/backslash/CRLF and option-like
  input preservation, and absence of an injected header or second credential.
  Successful classified and abstained results produced only status and topics.
  The guide's ten repository-relative links resolved. The guide was checked
  against SDK v1, REST v1 and the shared advisory schema and authority boundaries.
- AC-02 PASS. The same executable test checked invalid JSON input and malformed
  bearer rejection before connection, HTTP 401 with sensitive headers/body,
  HTTP 307 without redirection, malformed and duplicate-key JSON, wrong response
  media type, a response beyond the size bound, and HTTP 503 through the real
  standalone serve path. Every failure had empty stdout and only the expected
  redacted stderr. Neither the client nor the local harness writes mailbox state.
- PASS. cargo test --locked --offline -p fdemailclassifier-server -- --test-threads=1.
  Five repository router tests passed, including authorization/order, rate
  limit, disconnect/cancellation, real synthetic worker and authority revocation.
- PASS. cargo fmt --manifest-path examples/http/Cargo.toml -- --check and
  cargo clippy --locked --offline --manifest-path examples/http/Cargo.toml --all-targets -- -D warnings.
- PASS. Parsed each registry package from the example lock and verified all
  103 names, versions, registry sources and SHA-256 checksums against the root
  lock. The exact audited Rust graph has no additions. The client uses installed
  curl as a subprocess and does not redistribute it. Cargo-deny was unavailable.
- PASS. git diff --cached --check and the staged source native validator
  powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root (Get-Location).Path
  passed with 208 records using the canonical LF checkout and long absolute root.
  The source commit and its seven files were read back from authoritative main.

The Hyper client feature required an additional, unavailable offline
dependency. The published implementation uses system curl and the existing
Serde and core types. During development, the first curl run exposed an stdin
pipe lifetime error. The verified source closes the configuration pipe before
reading from curl and passed after the correction. A concurrent Windows build
also encountered a transient output-file lock and completed after the prior
test process exited.

The coordinator inspected the client trust boundary and documentation before
publication. Independent Epic acceptance is still assigned to the separate
D006 gate and review tasks. Verification used no live model, email, FDFiles
service, external deployment or package release.

## Preserved cleanup blocker

Both test listener tasks stopped and port 18740 has no remaining listener.
The only retained build output from this task is ignored Git content at
C:\GitHub\fdec040-isolated\target\fdec040 inside its isolated worktree.
Automatic command review rejected the exact recursive PowerShell deletion
before execution, reporting "blocked by policy" with no narrower reason.
The denied target and the containing worktree were preserved. Do not remove
the parent worktree as an indirect way to delete the denied path.

Resume after the command policy explicitly permits cleanup of this exact
owned build directory or verified authorized cleanup has already removed it.
Refresh authoritative main and revalidate the existing owner, task, rules and
evidence. After verified cleanup, publish first closure and its version request
and remove the now-clean isolated worktree through the authorized Git path.
