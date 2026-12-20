# FDEC-052 exact SDK offline publication boundary

The [owned manual readiness](exact-sdk-offline-readiness-v1.json) was published
and read back at `6ab24ef641ff32b1c7b058e76873290994a28bc1`. The tested source tree was
`d0ad9299ab9475e84c89d2d0b9893fe9704544e1`. FDTasks 5.13 policy
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and repository rules
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`
govern this checkpoint. The SDK source producer was
`93dbbe9d360fa11cb92713390ecc991c2fd5d85b`. The real code archive
`fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz` was 330489 bytes
and SHA-256 `97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f`.
The FDEC-053 archive checkpoint binds its packaging, audit and native evidence.

## Offline results

- PASS `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
  with Rust/Cargo 1.98.0 and local cached dependencies. Windows PowerShell
  5.1.26100.33648, CPython 3.13.17 and Git 2.45.1.windows.1 were used.
- PASS `powershell -NoProfile -File <owned>/sdk_fixture.ps1 -CanonicalPublisher <pinned-blob> -Verifier <compiled-cli> -Python <CPython>`.
  The scratch driver reused the setup, synthetic public test vector, signer,
  staging and negative-check functions in
  `docs/release/fdupdate/Test-StageRelease.ps1`. Its Git fixture committed
  the dormant YAML at the intended workflow path and one approval manifest
  with SDK producer revision, exact bytes and synthetic approvals. The fixture
  used `0.0.0-fixture`, `fixture-product/fixture-sdk/linux/x86_64`,
  `x86_64-unknown-linux-gnu`, `fdec-c-abi/1` and `gguf/3`. The unchanged
  `docs/release/fdupdate/Stage-Release.ps1` verified the exact staged copy
  through the production FDEC-051 verifier and wrote the one-target handoff.
  The publisher and YAML remained byte-identical to their approved inputs,
  and the staged verification inputs were removed.
- PASS `python -I -S -B <owned>/verify_wire.py scripts/fdupdate/test_publication.py <stage> <approval-manifest>`.
  The driver invoked existing `verify_stage` and captured the mock peer's
  already validated receipt. The Python entrypoint came from FDUpdate
  `08eb43300c7052902f57b722586ba7e564009e9f`, SHA-256
  `b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08`.
  The mock transport parsed the emitted multipart plan and asset, checked
  the exact size and digest above, and returned sequence `735`, release
  `gh-735-9f1eaf20f100173829a61aab44b838d6`, request
  `github-735-9f1eaf20f100173829a61aab44b838d6` and plan digest
  `65da092c66f131a23593c3adc687a643c4dad52156969628c24ef274e8fc761d`.
  Socket creation failed closed during the fixture. The existing peer's
  lost-response replay returned the same receipt and request with a fresh
  synthetic token. Its changed request and bad receipt checks still passed.
  The synthetic GitHub workflow revision supplies the FDUpdate wire source
  identifier. The signed artifact manifest separately checks the actual SDK
  producer revision above.
- PASS Same-length scratch inbox copy with one byte changed had digest
  `4f67a8e8499c141f30b8a28e093238e36f5153ff6871ffa72cf010e9931eced6`.
  With the original approvals, staging rejected it with
  `Staged artifact integrity differs from the approval` and removed the
  partial stage before any publisher handoff. The scratch input was left as
  supplied. The retained archive and its outer receipt were read before and
  after, preserving the original size and digest and receipt SHA-256
  `d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae`.

| Fixture identity | SHA-256 |
| --- | --- |
| Compiled FDEC-051 verifier | `50147e0772e083afd7275d7cb28a04505c4357b210eccd37591e0415c60d415d` |
| Scratch PowerShell driver | `b3186560a55900fda21c975f83a69c06f2b1d8f9b657aa8cd05d61d6a48010bc` |
| Scratch Python receipt wrapper | `bf941682607d3a81e4fa52a7d654367c05376ce831363fd7b175263b7fcb67db` |
| Fixture approval manifest | `1af7b67cd451ec91d71e11cc360120b5c79a45a8c3cce1200acc500cd0abd754` |
| Fixture signed manifest | `60179e82dd127d6b99eaa0ee32d5038276100c676e50e97f502a112a2ad6b270` |
| Fixture detached signature | `63e0d2844557f5869f64c634ed786ade2494499891190ec8cd21cc7fdf4d74a2` |
| Workflow recipe | `24ed163ea4169c3e913f91f65e4c2ae301f78d904cea0265429ff37c16ef3fda` |
| One-target handoff | `01ddedd3fd838b9ad0431c8164f12ee1278498216f4ab45867d23654c8474f29` |

The verifier, signing inputs, fixture checkout and scratch drivers shared
one owned temporary lifetime. The seed copy was removed after signing and
the temporary directory's absence was checked on exit. The readiness
repository validator passed 223 records after restoring the checked-out
exact LF bytes of two accepted historical Python evidence files that the
host's checkout conversion had materialized with CRLF. Their committed
blobs were untouched. Independent review and runner qualification remain
pending.

## Administrator handoff and restart

At the pinned revision, the [owner-authenticated repository creation handler](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/crates/fdupdate-web/src/main.rs#L6288)
accepts public visibility with explicit `product_id`, `component_id`,
`github_repository`, `workflow_ref`, `environment` and `allowed_ref`
fields. Owner session and CSRF validation guard the route. The explicit
fields use `create_repository` with `BoundTargets`. The simplified key
form uses the broader Repository mode. Bind the real repository
`fedrnv/FDEmailClassifier`, exact workflow ref
`fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main`,
`fdupdate-release` environment and `refs/heads/main`. The initial bound
record checks the primary product/component. The administrator uses the
upstream [owner-only scope tool](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/platform-self-update.md)
to set the approved exact platform and architecture tuples including the
primary pair, with the current credential generation. The operation audits
the scopes, advances the generation and rotates the publishing secret.
Keep the rotated secret in the protected GitHub environment. Direct
registry editing bypasses these operational safeguards.

These findings are from pinned source and the local mock transport. The
upstream registry and gateway fixture suites were skipped because direct
locked dependencies such as `tempfile 3.27.0` and gateway `reqwest 0.13.5`
were unavailable in the local Cargo cache. The credential, API, visibility
and scope configuration for an actual deployed instance are unverified.
Resume following administrator provisioning of the public, exact-bound
server repository and protected GitHub environment, independent exact
activation review, runner qualification and explicit operator approval
for an authorized live attempt. The production workflow path is absent.
No release, model, issue, dependency/topology transition or version request
was made. FDEC-052 remains Blocked.
