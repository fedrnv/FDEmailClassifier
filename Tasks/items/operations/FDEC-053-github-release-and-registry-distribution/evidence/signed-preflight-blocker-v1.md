# FDEC-053 signed offline preflight

Owned resumption and base commit `7ad7f250cae02b56e0e2c53a36b0b462db43e182`. Tested staged source tree
`ee67e5d7fd9b76fc63c693142b5c459a675e2396`. Manual FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`. Repository
rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. [Resumption readiness](signed-preflight-readiness-v1.json)
SHA-256 `5069ada2118a1765adbd8185c2ba5551ef1773edd16de247410110cc9168687f`. Observed at 2026-12-20T14:38:00Z.

## Local outcomes

- `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
  built the published FDEC-051 verifier, executable SHA-256 `d2fa8f128831ac7c6df087d516d8a4be4b7214ddd9e7a5c455fdd2ebfcecfccf`.
  Registry index entries and crate archives were copied from the installed
  cache for the exact lockfile inside managed scratch. Network was unused.
- `node --check scripts/publish/dry-run.cjs` and
  `node --test scripts/publish/test-dry-run.cjs` passed with
  `FDEC_RELEASE_VERIFIER` set to the built executable. The existing 20 checks
  passed. The signed suite passed 16 CLI subtests with synthetic keys and
  bytes. It verified all four planned destinations, complete signed artifact
  lengths and hashes, candidate approval, compatibility and authenticated
  evidence. Valid but differently bound signed manifests, invalid trust
  inputs, changed signatures, missing files and altered bytes failed with
  no partial report and preserved inputs. Both dry run modes disabled issuance.
- `git diff --cached --check` and
  `powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
  checked the exact staged source and checkpoint. Windows administrator
  context, Rust 1.98.0, Node.js 24.22.1 and Python 3.13.17.

## Source file SHA-256

- `scripts/publish/dry-run.cjs` `2a0f7035392fee66717a3a88a92b2614b3330f1bab4b2a0cdc28b8691d66f533`
- `scripts/publish/test-dry-run.cjs` `51fc1eb1f760477599757f81e767825896f9b3938b0081829dc4909e3e3fb9f7`
- `docs/release/public-distribution.md` `77b16e250b65c093dbe40d8d0d4bee96d7afd992048c342069c817276fe62c6e`

## Remaining gates and restart

The local signed mode covers one platform and a complete approved code
inventory per invocation. It authenticates source, canonical version, SDK
or binary byte identities and references using the separately trusted
FDEC-051 verifier and key. Operator verification of package metadata,
contents, build and license evidence, distribution authority, combined
multi-platform scope and registry identities remains required. The published
FDEC-050 build matrix is available. The final publication graph and any
hosted dispatch must be separately admitted. FDEC-055 real version
configuration and the separate FDEC-052 route remain blocked.

Resume on revalidated ownership with exact approved version, source, packages,
trusted verifier and key, complete license and compatibility records, reviewed
registry targets and scoped credential readiness. Finish D008 integration and
independent review and the applicable release acceptance and obtain explicit
operator issuance authority. No release, tag, upload, hosted dispatch or
credential use was exercised. No Done event or first version request was created.

All verification targets, caches and fixtures were contained in one Python
`TemporaryDirectory` under the repository's ignored `local` directory. The
test runner left no fixture files there. Source publication requires the
managed scratch directory and any in-worktree build target to be absent.
The newly owned checkout is eligible for disposal after exact publication.
