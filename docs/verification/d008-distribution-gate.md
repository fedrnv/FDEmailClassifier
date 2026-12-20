# D008 local integration gate

Run this gate in an elevated Windows x64 PowerShell 5.1 session from a clean,
exact-LF detached checkout of the published candidate. Use Git, Python 3.13,
Node 24 and the installed Rust 1.98.0 MSVC toolchain. Put disposable checkouts
and scratch under ignored project-local `local/`.

The gate requires the retained FDEC-053 archive and its outer `SHA256SUMS`
receipt in one directory. The archive is 330,489 bytes and has SHA-256
`97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f`.
If restoring the archive, use the [FDEC-053 archive recipe and audit record](../../Tasks/items/operations/FDEC-053-github-release-and-registry-distribution/evidence/linux-sdk-audit-context-v1.md)
for producer `93dbbe9d360fa11cb92713390ecc991c2fd5d85b` on Ubuntu 24.04 x86_64.
Use a local FDUpdate Git object store containing
`08eb43300c7052902f57b722586ba7e564009e9f` and an already populated Cargo
sparse registry containing the entries in `scripts/release/Cargo.lock`.
The runner reads these inputs in place and imports only the locked release
verifier crates into its managed, offline scratch Cargo home.

```powershell
$projectLocal = 'C:/GitHub/FDEmailClassifier/local'
$candidate = git rev-parse HEAD # Compare with the published candidate SHA first.
$sdk = Join-Path $projectLocal 'evidence/FDEC-053/sha256/97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f'
$upstream = 'C:/GitHub/FDUpdate' # Local Git objects, read-only.
$registry = '<path to populated local Cargo registry directory>'
$python = (Get-Command python -CommandType Application | Select-Object -First 1).Source
& .\scripts\Invoke-LocalVerification.ps1 -Program $python -ArgumentList @(
    '-I', '-B', 'scripts/verification/d008.py', '--candidate', $candidate,
    '--sdk-dir', $sdk, '--fdupdate', $upstream, '--cargo-registry', $registry
)
if ($LASTEXITCODE -ne 0) { throw 'D008 local integration gate failed.' }
```

| Boundary | Local evidence |
| --- | --- |
| Build and package graph | The existing workflow-policy fixture checks the manual build, cleanup and dormant FDUpdate command graphs and rejects changed or unreviewed inputs. The gate checks the retained archive receipt, inner checksums, package recipe and every tracked payload against Git. The unchanged FDEC-050 Windows build and FDEC-053 native and reproducibility proofs supply the heavy build evidence. |
| Shared archive and trust | The gate signs one archive with a public test vector, checks approval and compatibility with the production verifier and stager, then runs the pinned FDUpdate publisher through its socket-blocked peer. The peer checks the emitted request and digest, retry and receipt. The same staged archive, signed manifest and signature also pass both GitHub preflight modes with issuance disabled. |
| Registry, rejection and model boundary | The existing dry-run suite covers the synthetic crates.io, PyPI and GHCR inventories. The existing stager tests cover separate model admission, rights, signature and compatibility. The shared-archive fixture rejects a same-length byte change before handoff and again after rewriting its unsigned receipt. It checks that the original archive, receipt and fixture inbox are preserved. |
| Rollback and cleanup | The retention cutoff, pagination and HTTP failure behavior are tested with the existing mocked cleanup suite. The rollback procedure and pinned backend fixture retain the separate [FDEC-054 rollback proof](../../Tasks/items/operations/FDEC-054-manual-artifact-cleanup-and-rollback/evidence/verification-v2.md) and [FDEC-052 backend proof](../../Tasks/items/operations/FDEC-052-fdupdate-publisher-integration/evidence/pinned-fdupdate-backend-verification-v1.md). The backend proof covers separately generated synthetic assets, while the shared SDK runs through the mock peer. |
| Ledger | The existing focused version-publication test uses a disposable local Git origin to check allocation, replay and rejection. |

Expected output ends with `PASS: D008 targeted local gate` and exit 0 from
managed cleanup. Record the candidate SHA and tree, developer and historical
policy hashes, tool versions, command output and cleanup in task evidence.
D008 covers local development acceptance. Operational issuance and activation
require separate D016 authorization and verification.
