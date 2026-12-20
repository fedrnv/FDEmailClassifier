# FDEC-052 offline signed route verification and cleanup blocker

Owned resumption 85a9ffcc4931c127b1dbe0c05c58e81989b0cea2 is published. The retained candidate is staged in
`local/f52-signed-route/repo`, exact source-only stage tree
`6f0814fe8fdae08a8e2645493fb7863f65898ffc`. This record publishes verification and blocker evidence only.
The source is retained locally. FDEC-052 remains open and has no version request.

## Focused Windows verification

The enabled Windows Administrator token, PowerShell 5.1, CPython 3.13.17,
Git 2.45.1.windows.1 and Rust/Cargo 1.98.0 were used. FDTasks 5.13 policy
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and repository rules
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`
are bound by the exact published readiness.

- PASS `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
  using the published FDEC-051 sources. The compiled synthetic verifier
  binary SHA-256 was `eaf538ac08ed658ee51a8144a2f0eb94614637a18fa670b91cbd9f7dfcb33ba2`.
- PASS `python -B scripts/fdupdate/test_publication.py --upstream C:/GitHub/FDUpdate ../run ../target/debug/fdec-release-manifest.exe`.
  The reviewed FDUpdate source is
  `08eb43300c7052902f57b722586ba7e564009e9f`, and the exact implementation is
  the pinned Python example. Each SDK, CLI, server and separately admitted
  model synthetic artifact was signed by the compiled CLI, verified against
  the staged bytes and checked through mocked OIDC and transport. License
  references, approvals, scope, lost-response receipt retry, conflicts and
  unchanged prior handoff were checked.
- The first harness run exposed a mistyped public test vector. The next
  run found the synthetic artifact manifest URL suffix rejected by the
  actual verifier. After correcting those fixture defects, the focused
  harness passed. Intentional failures covered altered manifest/signature,
  wrong key, wrong expected ABI, a manifest for a different file, incorrect
  signed SemVer, package producer commit, artifact kind and license and model
  admission. They left no new publisher handoff.
- PASS `git diff --cached --check` and
  `powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
  before publication of this blocker. GitHub public workflow inventory and
  exact Git tree expose only build and cleanup.

The rendered template and reached source were reviewed locally. The graph
starts with Bash workflow/source identity checks and a pinned GitHub checkout.
PowerShell checks independently pinned manifest, detached signature, public key,
verifier, compatibility and exact staged artifact. It authorizes handing the
staged bytes to the pinned Python publisher only after comparing signed and
approved release identities. The Python helper handles run identity, OIDC,
FDUpdate plan/upload and the resulting receipt. The test scripts are outside
that graph. Qualification used Windows and synthetic keys and files.
Linux PowerShell execution and the live workflow, repository and server
configuration are still pending. No credentials, real key, private artifact,
hosted execution, server action, publication or live release were involved.

## Cleanup and restart

The harness disposed of its generated synthetic subdirectories. The outer
Cargo `local/f52-signed-route/target` and empty temporary parent
`local/f52-signed-route/run` were created separately within the task's
ignored root instead of sharing the harness's automatic lifetime. The tool
rejected the exact cleanup command before execution with `blocked by policy`.
Read-only inspection confirmed both remain at those paths and are ordinary
directories. Their removal was not retried. The disposable clone still
contains the staged, unpublished candidate.

Have the owner or authorized host operator remove the exact Cargo target and
empty temporary parent. Preserve the staged candidate checkout. After verifying
their absence, refresh authoritative main, confirm the owned claim and the
five exact candidates below, and publish an updated readiness and owned
resumption before publishing verified source. Reuse the focused results
only if source, policy, environment and verification identities still match.

After offline source publication, the independent prior hosted activation
blocker remains. Admit the exact reviewed publication graph. Obtain an
authorized administrator's confirmation of the live public repository,
precise GitHub identity and bound target scopes, supported provenance
mode, public channel presentation and signing authority. Resolve release
eligibility and licenses for the actual bytes and obtain explicit authority
before a real dispatch. Keep the publication workflow inactive until those
gates are met.

## Retained candidate

- docs/release/fdupdate/README.md Git blob 8e43f88e2284b350d87a8af9d696a91ba8167eb1, SHA-256 58f06735d2ef4ac507f883069005abd1e41eea8332939c2b573ee9c39ca38656
- docs/release/fdupdate/Stage-Release.ps1 Git blob d0f97353ad8f7e6cae4564b61dfc14431ac87f4e, SHA-256 ad212061fae2cbccaf9441b174764955e94bd49a39d1b919828cb332c21ef35b
- docs/release/fdupdate/Test-StageRelease.ps1 Git blob de5a1e2932e3c38c1b060602159beee34495a436, SHA-256 cfa825f2e13bdf3fd1e00ce12958c8a8b9636bcf8ad289006838f79823045e81
- docs/release/fdupdate/fdupdate-release.yml Git blob 1dab52d2fa7cd9324462087e2bd77e3fce4d6f5f, SHA-256 5b18a26fd7167ed4a010e90949a0214c976b3e26a957a9f147f28ae335fa64dc
- scripts/fdupdate/test_publication.py Git blob a2f6edb43fd332a92624facc97a68ee3b8ab12e4, SHA-256 58751cf80021691c6c863fd2a98c14930f603ffd3c890555f5651709f57e3743
