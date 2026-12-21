# Manual FDUpdate workflow template

Keep [fdupdate-release.yml](fdupdate-release.yml) here until separate
operational authorization. The local repository validator admits publication
only when the installed workflow, this template and the staging script match
the reviewed bytes exactly. Use an LF checkout for this byte check.
FDEC-051 owns artifact signing and verification. FDEC-052 owns publication
integration. The template handles one independently approved SDK or library,
CLI, server, or model artifact per manual dispatch.

## Build and handoff

For the initial Linux x86_64 Rust SDK source artifact, use the already verified
FDEC-323 recipe from the exact published assembly source:

```bash
bash scripts/package/rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 /absolute/output/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz
```

The expected result is 287268 bytes and SHA-256
`5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`.
The release job consumes a single approved package from the fixed read-only
runner inbox `/var/lib/fdec-release/inbox`. Provision the inbox out of band from
the verified output before dispatch. The workflow performs no package
acquisition, model conversion, training or artifact discovery. A model package
needs independently approved bytes and must fit the 536870912-byte FDUpdate
limit. The 543424688-byte stock package is ineligible.

Provision `/var/lib/fdec-release/publisher/fdupdate-publish.py` from an authorized
FDUpdate checkout. On Linux, write the exact Git blob to a new trusted local
file and verify its digest before installing it read-only:

```bash
git -C /authorized/path/FDUpdate show 08eb43300c7052902f57b722586ba7e564009e9f:docs/examples/github-actions/fdupdate-publish.py > fdupdate-publish.py
printf '%s  %s\n' b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08 fdupdate-publish.py | sha256sum --strict --check
```

The stager verifies the publisher digest before and after the copy. The workflow
needs no cross-repository download or credential.

Provision the exact approved Linux x64 build of the FDEC-051
[fdec-release-manifest CLI](../artifact-manifest-v1.md) separately from the
package inbox. Place it at `/var/lib/fdec-release/signing/fdec-release-manifest`
with execute permission. Place the independently trusted raw
`public-key.bin`, reviewed original `artifact-manifest.json` and detached
`artifact-manifest.sig` in the same read-only signing directory. Use stable
files with trusted, non-link parents. Keep the private signing seed outside
the runner.

In the protected release environment, set `FDUPDATE_VERIFIER_SHA256`,
`FDUPDATE_PUBLIC_KEY_SHA256`, `FDUPDATE_SIGNED_MANIFEST_SHA256` and
`FDUPDATE_SIGNATURE_SHA256` from independent approvals of those four files.
Set `FDUPDATE_SIGNED_PLATFORM`, `FDUPDATE_SIGNED_ABI` and
`FDUPDATE_SIGNED_MODEL_FORMAT` from the approved compatibility decision.
The platform triple must match the FDUpdate OS and architecture. The approved
signed manifest describes exactly one asset and agrees with the FDUpdate
approval on release SemVer, package producer commit, filename, kind, size,
digest and license evidence. CLI and server packages both use the signed
`binary` kind, with the exact selected filename and FDUpdate target bound by
the separate approval. For models, the signed license evidence identifies
the redistribution-rights decision, and the signed model admission identifies
the distinct exact-artifact admission decision.

## Activation and authorization

1. After independent activation review, runner qualification and release
   approval, install the template at exactly `.github/workflows/publish.yml`. GitHub signs this workflow path for
   publication. The stager copies its exact committed bytes into the isolated
   publisher workspace at the upstream recipe path
   `.github/workflows/fdupdate-release.yml`.
2. Use an isolated, single-use Linux x64 runner in a runner group restricted to
   the approved repository and workflow, with independently approved Git,
   Bash, PowerShell and Python 3.11+ binaries and runtime configuration.
   Verify shell startup and Git configuration on that image, including inputs
   such as PowerShell profiles, Bash startup environment and Git filters.
   Mount the inbox, publisher and signing directories read-only with trusted,
   non-link parent directories. Dispose of the runner and its workspace after
   each attempt.
3. Restrict the `fdupdate-release` GitHub environment to deployments from
   `main`. This environment uses no required GitHub deployment reviewers.
   Have the FDUpdate administrator provision a **public** repository with
   `bound_targets` access,
   the exact GitHub repository `fedrnv/FDEmailClassifier`, the exact workflow ref
   `fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main`, the
   environment `fdupdate-release`, and the ref `refs/heads/main`. Confirm
   explicit registered product, component, platform and architecture tuples for
   each intended artifact. The upstream `repository` access mode authorizes
   arbitrary valid targets within its repository and derives GitHub identity
   from the signed claims. This template requires the server's exact
   identity/target binding. It currently supports the mode without mandatory
   artifact attestation. If the deployment cannot enforce the exact binding or
   requires provenance attestation, qualify the missing mechanism before activation.
4. Commit a reviewed `docs/release/fdupdate/release-manifest.json` in the
   [version 2 example](manifest.example.json) shape. Record the approved version,
   artifact producer commit in `package_source`, exact byte count and SHA-256,
   and SHA-256 identifiers of the approved D007 security/privacy evidence,
   D008 qualification evidence and operator decision. The `publication`
   object records the exact administrator-confirmed origin, project key, server
   signing key ID and target tuple, the inbox filename, and the reviewed public
   ASCII comment. The stager checks the protected destination and dispatch
   values against this manifest. Reviewers resolve each approval identifier
   against the authorized evidence store and verify the signed release
   manifest and license or rights decision for these exact bytes.
5. For an SDK/library, CLI, or server package, record the exact artifact
   license audit in `code_license` and set `model: null`. State in the
   reviewed public comment that the code is available free of charge and
   commercial use is allowed under applicable license terms. See the example
   manifest for wording. FDEmailClassifier code is distributed under
   Apache-2.0. Include applicable third-party notices and exclude uncleared
   model material from code packages.
6. For a model, use a separate manifest and dispatch. Set
   `code_license: null` and record distinct exact-artifact admission and
   redistribution-rights decisions in `model.admission` and `model.rights`.
   Confirm the terms for commercial use and any required notices independently
   of the code license. Use only these verified terms in that model's comment.
   Set `FDUPDATE_APPROVED_MODEL_SHA256` to the independently approved artifact
   digest through the protected environment.
7. Set protected environment variables `FDUPDATE_APPROVED_SHA` to the exact
   approved checkout commit and `FDUPDATE_APPROVED_MANIFEST_SHA256` to the
   exact committed manifest digest. Set `FDUPDATE_ORIGIN`,
   `FDUPDATE_PROJECT_KEY` and `FDUPDATE_KEY_ID` through the same protected
   environment. Store `FDUPDATE_PUBLISHING_SECRET` only as a secret in that
   environment and scope it to this repository's publishing credential
   generation. The publish step
   obtains a short-lived GitHub OIDC token for audience `fdupdate-server`.
   Server signing keys, administration tokens and installation credentials stay
   outside the workflow. Clear or rotate authorization after the approved
   dispatch as directed by the operator.

The stager verifies the manifest and installed workflow against the approved Git
HEAD, runs the approved verifier against the staged artifact bytes, and
compares the authenticated release manifest with the FDUpdate approval before
writing a deterministic one-target
`FDUPDATE_PUBLICATIONS_FILE`. The pinned helper builds the plan from these
bytes and uploads the plan followed by the artifact to
`POST /v1/publishers/{project}/releases`. The server validates repository
authority and scope before ingesting the artifact and registers the release.
The helper checks the release, sequence and artifact digest in the returned
receipt. The comment is sent in publication metadata and stored in the
server audit. Configure public repository visibility and a display name that
communicates the code distribution terms in the administrator panel. Confirm
the public-facing metadata before activation.

If the response is lost, inspect the receipt or authorized audit records.
Re-run the same authorized GitHub run with the original inputs, approvals,
server binding and exact inbox bytes. The retry obtains a fresh OIDC token
and keeps the request ID, plan and comment stable. A new dispatch gets a new
request ID. A changed input under an existing request ID conflicts at the
server. The helper does one attempt and uses the original run creation time
for the plan's seven-day validity window.

Reachable workflow stages are Bash ref checks, pinned checkout, PowerShell
identity/schema/package checks and staging, local SHA-256 and detached
signature verification using the pinned FDEC-051 executable, staging of the
pinned upstream publisher, then Python publisher API/OIDC/receipt
handling. Python runs with `-I -S` to keep the staging directory and site
customization outside module discovery. Run acceptance locally. Recheck the
transitive graph and live server policy before activation. [Pinned FDUpdate publication contract](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/github-actions-publication.md)

## Local verification

From the repository root, provide an authorized FDUpdate checkout and an
existing ignored scratch directory. Set Cargo's target directory and temporary
paths under managed scratch first, then build the published verifier locally:

```text
cargo build --manifest-path scripts/release/Cargo.toml --locked --offline
python -B scripts/fdupdate/test_publication.py --upstream <FDUpdate-checkout> <ignored-local-directory> <compiled-fdec-release-manifest>
```

The harness reads the pinned Git blob into a managed fixture under the supplied
scratch directory. It stages SDK, CLI, server and separately admitted model
packages signed by the compiled CLI with a synthetic key and uses the pinned helper through a mock HTTPS connection.
It checks exact multipart/header binding, scoped credentials, upload and
receipt validation, lost-response retry, and conflict rejection. It rejects
uncleared models, untrusted signature inputs and signed manifests that differ
from the release approval locally. These checks use synthetic
credentials and make no external requests.
