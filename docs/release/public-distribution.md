# GitHub Releases and public registry preparation

Prepare code distributions locally on an exact source commit. Resolve the
signing, compatibility, license and registry gates before requesting separate
authorization to issue a release. This procedure covers archives, crates,
Python wheels and container images containing code. Model weights and datasets
require separate admission and redistribution rights.

## Prepare a dry run

1. Select the full source commit and approved canonical version. Keep the
   candidate package bytes, checksum receipt and build inputs together in an
   operator-owned local directory. Use the existing [Rust SDK source package
   recipe and checksum verification](rust-sdk-checksum.md) for a Linux x86_64
   source archive. Its FDEC-323 receipt is a reproducibility fixture. D007
   package verification applies to its recorded candidate and package type.
   Keep each crate, wheel and OCI archive with its own build and verification
   evidence. FDEC-050 records the qualified manual build matrix.
2. Record the exact outer archive digests in `SHA256SUMS` using the lowercase
   GNU `sha256sum` format with bare filenames. Include exactly the listed
   candidate assets and keep the original receipt for each digest. The Rust
   SDK's internal checksum inventory stays inside its archive.
3. Use the following candidate shape. Set unused registry targets to `null`.
   The initial supported targets are the project repository on GitHub, one
   project crate, one project wheel and one project-scoped GHCR image per
   candidate. The names and versions below are illustrative. Confirm actual
   ownership, availability and visibility separately for every intended target.

   ```json
   {
     "schema": "fdec-code-distribution/v1",
     "source_commit": "1234567890abcdef1234567890abcdef12345678",
     "version": "1.2.3.4",
     "checksums": "SHA256SUMS",
     "targets": {
       "github": {
         "tag": "v1.2.3.4",
         "archives": ["fdemailclassifier-rust-sdk.tar.gz"]
       },
       "crates_io": {
         "name": "fdemailclassifier",
         "version": "1.2.3",
         "artifact": "fdemailclassifier-1.2.3.crate"
       },
       "pypi": {
         "name": "fdemailclassifier",
         "version": "1.2.3",
         "artifact": "fdemailclassifier-1.2.3-py3-none-any.whl"
       },
       "ghcr": {
         "image": "ghcr.io/fedrnv/fdemailclassifier:1.2.3.4",
         "artifact": "fdemailclassifier-server.oci.tar"
       }
     }
   }
   ```

4. Run from the repository root with Node.js 24 and direct paths to the
   candidate JSON and a controlled, read-only artifact directory.

   ```text
   node scripts/publish/dry-run.cjs --dry-run <candidate.json> <artifact-directory>
   ```

   The command verifies the declared target and filename bindings, checks the
   complete checksum inventory and reads each asset to verify its digest. It
   prints the candidate JSON SHA-256, source commit, version, destinations, asset
   byte lengths and digests, checksum receipt SHA-256 and draft public notice
   only after all checks pass. The report always has `issuance_enabled: false`.
   A failure returns a nonzero exit status and leaves the input files intact.
   Save the successful output alongside the package and review evidence.

## Verify a signed code candidate

Obtain independently approved SHA-256 values for the exact candidate JSON and
installed [FDEC-051 verifier](artifact-manifest-v1.md). Supply the approved raw
public key separately from the candidate and detached signature. Select the
expected platform, ABI and supported model format from reviewed package and
compatibility records. Keep the executable, public key and all verification
inputs in stable, operator-controlled storage with trusted parent directories
throughout the check. The model format describes compatibility. The code plan
excludes weights and datasets.

```text
node scripts/publish/dry-run.cjs --signed-dry-run CANDIDATE ASSET_DIR CANDIDATE_SHA256 SIGNED_MANIFEST SIGNATURE TRUSTED_VERIFIER VERIFIER_SHA256 TRUSTED_PUBLIC_KEY PLATFORM ABI MODEL_FORMAT
```

The command runs the strict verifier, matches the complete authenticated
artifact inventory to the plan and verifies the declared source commit. The
signed version follows the canonical mapping `MAJOR.RELEASE.EPIC+item.ITEM`.
For example, candidate `1.2.3.4` requires signed version `1.2.3+item.4`.
Registry versions still require their separate review. The report includes the
exact manifest, signature, key and verifier SHA-256 values and the authenticated
build recipe and license evidence references. Both dry run modes report
`issuance_enabled: false`.

The signed mode applies to one platform. For a multi-platform release, prepare
and verify a separate full candidate inventory for each platform and review
the combined release separately. Resolve signed build and license references
and inspect actual package metadata and contents during the release review.

Run the local synthetic tests with `node --test scripts/publish/test-dry-run.cjs`.
Set `FDEC_RELEASE_VERIFIER` to the direct path of the executable built offline
with `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
to include the signed checks. Keep Cargo's target directory and the process
temporary directories in managed ignored local scratch. The tests use synthetic
keys and files and exercise both real CLIs.

## Review before requesting issuance

- Have the authorized verifier independently confirm the source commit and
  FDEC-055 version policy, compare the signed dry run with the package and
  build receipts, and record proof for the exact bytes at every intended
  destination, including platform, API and runtime compatibility. Resolve the
  authenticated evidence references against approved records. The operator
  determines release eligibility and issuance authority separately.
- Inspect the complete contents and build inputs of the exact distributions,
  including all container layers, for release-cleared components and excluded
  private mail, data, credentials and model weights. Include the project
  [LICENSE](../../LICENSE), [NOTICE](../../NOTICE) and applicable third-party
  notices. Record the exact license/security review and use the dry-run
  release wording for free distribution and commercial use subject to the
  applicable licenses. [Commercial-use policy](../legal/COMMERCIAL_USE_POLICY.md).
- Have the operator verify project ownership, exact availability and target
  visibility, final package metadata and scoped credentials outside the
  candidate file. For GitHub, verify the existing tag resolves to the approved
  commit and select exactly the approved archives and `SHA256SUMS`. The
  checksum inventory also lists the assets for any selected registry targets.
  Use the `--verify-tag` flag if GitHub CLI is the approved issuance tool.
  For crates.io, confirm that the selected crate's declared version, dependency
  order and publish permissions are appropriate. The current Cargo scaffold
  uses development metadata and `publish = false`. For PyPI, verify wheel
  metadata and supported tags, final public version and approved publisher
  configuration. For GHCR, verify the reviewed archive's OCI manifest digest,
  the target platforms and the exact registry digest and intended visibility.
  The local file hash and the OCI manifest digest identify different objects.
  Treat each registry version as a separately reviewed decision.
  [GitHub Releases CLI](https://cli.github.com/manual/gh_release_create),
  [Cargo publish](https://doc.rust-lang.org/cargo/commands/cargo-publish.html),
  [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/),
  [GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).
- Keep [FDUpdate publication](fdupdate/README.md) on its independently scoped
  FDEC-052 route. An approved artifact may be consumed there after confirming
  the same bytes and following its separate target, signing, model admission
  and credential gates. This local plan supplies no FDUpdate registration
  authority or public channel receipt.
- Finish the D008 gate and review and the applicable release acceptance.
  Bind the operator's separate issuance authorization to the exact reviewed
  source, candidate digest, package/checksum digests, review records,
  destinations and credentials scope. Any change requires review of the
  affected inputs and a new authorization for the revised set. Hosted
  publication additionally requires FDEC-050 command-graph admission and an
  explicitly approved manual dispatch.

After an authorized issuance attempt, compare each receipt with the approved
asset and checksum inventory before claiming completion. If a response is
unclear or only some targets succeed, inspect those receipts before considering
a retry. Preserve prior accepted artifacts and consult the [rollback
runbook](rollback/README.md) under separate operator authority.
