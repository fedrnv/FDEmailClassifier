# FDEC-040 closure verification

- Tested published resume commit `766bcd289c7d5c88a42f469b95791c9136b9f1f3` (tree `ea546f78328a3649f754f46998e504e8fec95ea1`).
- Originally published implementation `b8ba07d73be4505692bc5a1f4cb6da19206e22ea`.
  Git verified identical example, integration guide, relevant API and SDK
  documents and schemas, core and server sources, root lockfile and Rust
  toolchain between those commits.
- Task SHA-256 `2f32c7161a7142e369b9c007a863a5d7ba948bd5079b1a9f79e827de081d6c94`.
- FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
- Resume readiness SHA-256 `6c7a81bbd08a217c7bc3a5da2a0311c9fa06cce9ac9729eac931a9c6e740ca85`.
- Codex, Windows x86-64 MSVC, enabled Administrator token, Rust 1.98.0,
  system curl 8.21.0.

## Local results

- AC-01 PASS. `cargo test --locked --offline --manifest-path examples/http/Cargo.toml -- --test-threads=1`.
  The compiled example sent a synthetic request to the fixed numeric
  loopback route. The managed fixture verified method, path, the bearer,
  content type and exact decoded JSON fields, including quote, backslash,
  CRLF and option-like text without header injection. Classified and
  abstained results emitted only validated status and topics.
- AC-02 PASS. The same test verified invalid input and malformed bearer
  rejection before sending, redacted HTTP 401, HTTP 307 without following
  the redirect, malformed and duplicate-key JSON, wrong media type,
  oversized reply, and HTTP 503 through the real metadata-only service.
  Failure output contained the static diagnostic with empty stdout.
  The example and fixture perform no mailbox mutation.
- PASS. `cargo test --locked --offline -p fdemailclassifier-server -- --test-threads=1`.
  Five router tests passed.
- PASS. `cargo fmt --manifest-path examples/http/Cargo.toml -- --check` and
  `cargo clippy --locked --offline --manifest-path examples/http/Cargo.toml --all-targets -- -D warnings`.
- PASS. All eight integration-guide links and both client README links
  resolved. Compared the guide to the exact public REST v1 and SDK v1
  contracts, including the versioned schemas, bearer authority, advisory
  output, input bounds and unavailable classification path.
- PASS. All 103 registry names, versions, sources and checksum tuples in
  the example lock matched the root lock. This reuses the already audited
  dependency graph. No dependency or license changes. The example invokes
  the installed curl executable without redistribution.

The earlier checkpoint attributed all ten links to the guide. The current
byte-identical documents contain eight guide links and two example README
links. An initial local assertion used the earlier attribution and stopped
before Cargo started. Correcting the assertion verified all ten links.

The operator reported removing the exact previously denied path
`C:/GitHub/fdec040-isolated/target/fdec040`. Codex independently verified
its absence and confirmed that the containing worktree had no unique,
untracked or ignored changes at the published commit
`2a948d2423708c0f0528e654649ec7de844613b3`. After the resume readback,
normal Git worktree removal removed the clean worktree. The rerun used
one managed disposable Cargo target created before the first command.
That target was absent after the run. Both test listeners stopped and
numeric loopback port 18740 was available.

Synthetic inputs and credentials stayed local. D006's independent
integration and review tasks cover the integrated candidate.
