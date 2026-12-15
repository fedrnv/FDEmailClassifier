# Locked Cargo supply-chain review

The local review covers the root Rust workspace, the separately locked Python extension, and the standalone HTTP example. Run it from a clean checkout of the candidate. Keep the Cargo cache, cargo-deny executable, RustSec checkout and output in operator-controlled locations.

## Inventory and scanner

Use Rust and Cargo 1.98.0. Prepare the locked crates for the three manifests with `cargo +1.98.0 fetch --locked --manifest-path <manifest>` while network access is available. The exporter and scanner use the local cache offline. Record the candidate commit and the SHA-256 of the cargo-deny 0.22.3 executable obtained from the upstream release. Query the official RustSec repository, record its full revision and check out that revision in an operator-owned scratch directory. The scanner expects the checkout name cargo-deny 0.22.3 uses for the official URL. cargo-deny may create its `db.lock` beside the checkout.

```powershell
$manifests = @('Cargo.toml', 'bindings/python/Cargo.toml', 'examples/http/Cargo.toml')
foreach ($manifest in $manifests) {
    cargo +1.98.0 fetch --locked --manifest-path $manifest
    if ($LASTEXITCODE) { throw "Could not cache $manifest" }
}
$upstream = 'https://github.com/RustSec/advisory-db.git'
$head = git ls-remote $upstream HEAD
if ($LASTEXITCODE -or $head -notmatch '^[0-9a-f]{40}\s+HEAD$') { throw 'Cannot resolve RustSec HEAD' }
$revision = ($head -split '\s+')[0]
$db = Join-Path $scratch 'advisory-db-3157b0e258782691'
git -c core.autocrlf=false clone --no-checkout $upstream $db
if ($LASTEXITCODE) { throw 'Cannot clone RustSec' }
git -C $db -c core.autocrlf=false checkout --detach $revision
if ($LASTEXITCODE) { throw 'Cannot pin RustSec' }
.\scripts\security\Export-CargoSbom.ps1 -OutputPath (Join-Path $scratch 'cargo.cdx.json')
.\scripts\security\Invoke-CargoReview.ps1 -CargoDeny $verifiedCargoDeny `
    -CargoDenySha256 $verifiedCargoDenySha256 -AdvisoryDb $db -AdvisoryRevision $revision
```

Set `$scratch` to an existing empty directory. Use the reviewed upstream receipt to set `$verifiedCargoDeny` and `$verifiedCargoDenySha256`. Use the same frozen revision to reproduce a result. Resolve a fresh upstream revision when making a new security decision. [cargo-deny offline options](https://embarkstudios.github.io/cargo-deny/cli/common.html), [RustSec advisory configuration](https://embarkstudios.github.io/cargo-deny/checks/advisories/cfg.html).

The exporter writes CycloneDX 1.6 JSON with direct dependency edges and an all-features graph for each lock scope. Each scope includes its build, development and target-specific resolution. An all-features graph is an inventory of possible dependencies for these manifests. It does not imply that every feature combination builds or that every crate appears in an individual artifact. Graph-scoped references allow a package to appear in more than one scope. Lock SHA-256 properties identify the exact lockfile bytes. Registry package URLs identify crate names and versions. Declared SPDX terms describe the manifests. The license-policy scan checks their allowability separately. [CycloneDX 1.6 JSON reference](https://cyclonedx.org/docs/1.6/json/).

The scanner uses the checked-in license policy and checks advisories, bans, licenses and sources for both default and all features. Yanked versions and applicable unsound or unmaintained advisories fail the local scan. A missing tool, lock, input, bad checksum, mismatched advisory revision or failed scan blocks a clean result. A successful export only establishes inventory. Preserve the scanner diagnostics and record the disposition of each finding. Use the adopted notices for exact crate versions and check the actual package contents before redistribution. [Cargo dependency notices](../api/dependency-notices), [repository legal policy](COMMERCIAL_USE_POLICY.md).

## FDEC-047 findings

The three locked graphs were reviewed at source `e2a5f98bd1e5404fc91a96a17d222493f73c254c` with RustSec `e38d1f9528843c0beafa140dfd9f646e74728dec`. All six scans passed sources, bans and licenses. The dependency-ban check warned about two locked `syn` versions. Some graph-specific license exceptions were unused. All six scans returned an advisory failure.

| Locked finding | Affected inventory | Disposition |
| --- | --- | --- |
| `curve25519-dalek 4.1.3`, [RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620.html) | Root, Python and HTTP, default and all features | For this exact version, the affected AVX-512 backend requires a nightly compiler and CPU support. The previously audited crate gates that code on its nightly configuration. The pinned stable 1.98.0 Windows configuration had no forced Rust flags. Each actual build needs its own toolchain and flags evidence. Nightly, changed versions, alternate configurations and downstream builds require reassessment. Fixed upstream from 5.1.0. |
| `pyo3 0.23.5`, [RUSTSEC-2025-0020](https://rustsec.org/advisories/RUSTSEC-2025-0020.html) | Python, default and all features | The checked-in binding source had no direct reference to the affected `PyString` constructors. That search leaves generated code and downstream use unresolved. Keep the Python wheel blocked pending an upgrade or review of those paths for the exact build. Fixed upstream from 0.24.1. |
| `pyo3 0.23.5`, [RUSTSEC-2026-0177](https://rustsec.org/advisories/RUSTSEC-2026-0177.html) | Python, default and all features | The checked-in binding source had no direct reference to the affected `PyCFunction` closure constructors. Apply the same Python wheel block. Fixed upstream from 0.29.0. |

The scanner retains all three findings. The local Rust SDK checksum check covers source package integrity. Redistribution still requires operator authorization, material-specific review and the checks for each actual artifact. Separately acquired native code, model or dataset terms, Python distributions, and compiled artifacts require their own provenance and notices. [Prior exact Dalek and dependency notice audit](../api/dependency-audit-fdec328-v1.md), [Rust SDK checksum procedure](../release/rust-sdk-checksum.md).
