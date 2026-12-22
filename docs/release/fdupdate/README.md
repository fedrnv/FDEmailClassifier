# Manual SDK and model staging for FDUpdate

Install [fdupdate-release.yml](fdupdate-release.yml) only after separate
operational authorization. The local repository validator admits publication
only when the installed workflow, this template and the staging script match
the reviewed bytes exactly. Use an LF checkout for this byte check.
FDEC-051 owns artifact signing and verification. FDEC-052 owns publication
integration. The template handles one independently approved SDK or library,
CLI, server, or model artifact per manual dispatch.

## Build and handoff

The FDEC-323 Linux x86_64 Rust SDK source assembly was verified with the
following published source. For each publication, use the assembly source and
artifact bytes in its exact release approval.

```bash
bash scripts/package/rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 /absolute/output/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz
```

The expected result is 287268 bytes and SHA-256
`5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`.
A model package needs independently approved bytes and must fit the
536870912-byte FDUpdate limit. The 543424688-byte stock package is ineligible.

Export the publisher from an authorized FDUpdate checkout. On Linux, write the
exact Git blob to a new trusted local file and verify its digest.

```bash
git -C /authorized/path/FDUpdate show 08eb43300c7052902f57b722586ba7e564009e9f:docs/examples/github-actions/fdupdate-publish.py > fdupdate-publish.py
printf '%s  %s\n' b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08 fdupdate-publish.py | sha256sum --strict --check
```

The stager verifies the publisher digest before and after the copy.

Provision the exact approved Linux x64 build of the FDEC-051
[fdec-release-manifest CLI](../artifact-manifest-v1.md) and prepare a ZIP with
exactly these six regular entries. Use the approved filename in place of
`<approved-artifact-filename>`.

```text
inbox/<approved-artifact-filename>
fdupdate-publish.py
fdec-release-manifest
public-key.bin
artifact-manifest.json
artifact-manifest.sig
```

From the directory containing the reviewed files, an operator can create the
ZIP with `zip -X release-inputs.zip inbox/<approved-artifact-filename>
fdupdate-publish.py fdec-release-manifest public-key.bin artifact-manifest.json
artifact-manifest.sig`, naming each file explicitly. Keep the private signing
seed outside the bundle and runner. The bundle contains release material
cleared for distribution.

For an SDK or model, upload the approved ZIP as an asset on a draft GitHub Release in
`fedrnv/FDEmailClassifier`. Verify draft membership through the operator's
authorized GitHub access. Bind the release ID, asset ID, asset name, asset
size, ZIP SHA-256 and exact inner archive filename in the independently
reviewed `sdk-staging-input.json` or `model-staging-input.json`. Commit a reviewed
successor of this versioned input when approving a new ZIP and refresh its
workflow policy pin. Keep the Release in draft.

Dispatch [the staging workflow](../../../.github/workflows/stage-sdk.yml)
on `main` for the approved target. The workflow defaults to `sdk`.
The staging job declares `contents: write` for its ephemeral
built-in `GITHUB_TOKEN` so GitHub can serve the closed draft asset. The
workflow reads metadata and downloads the ZIP through direct asset GETs.
Its reachable commands perform no GitHub content writes and receive no
FDUpdate publishing secret or OIDC authority. GitHub must report the exact
asset identity and digest. The job checks the six-file ZIP inventory and
retains the original ZIP as a GitHub Actions artifact.

The staging run summary records the download link, run ID and attempt,
artifact ID and ZIP SHA-256. A fresh dispatch or a rerun records a fresh
artifact link. Signed-in GitHub users with read access to the public repository
can download the ZIP during its 11-day retention period. Release approval covers
distribution of the six-file bundle and the FDUpdate archive.
The existing manual Actions cleanup applies once the artifact is strictly
older than ten days. Rerun staging before publication if its artifact has
expired or has been removed.

After the activation steps below, dispatch the FDUpdate workflow on `main`
with the approved target. For `sdk`, it selects the latest SDK manual staging
run by dispatch order and requires success and the unexpired exact ZIP from its
current attempt. An explicitly supplied `staging_run_id` selects that SDK run
under the same requirements. For `model`, supply the exact model `staging_run_id`
from the approved publication checkout. The consumer fails if the selected run
is incomplete or its artifact is missing, expired, ambiguous or mismatched.
It checks the selected identity again after download and independently verifies
the ZIP against `FDUPDATE_INPUT_SHA256` for SDK or `FDUPDATE_MODEL_INPUT_SHA256`
for model in the protected release environment. The stager then verifies the
detached signature and artifact.

For CLI or server inputs, use the direct HTTPS path.
Set the authorized origin, immutable URL and independently approved archive
digest as `FDUPDATE_INPUT_ORIGIN`, `FDUPDATE_INPUT_URL` and
`FDUPDATE_INPUT_SHA256` in the protected release environment. The direct URL
must return HTTP 200 on the exact HTTPS host without redirects, query
parameters or credentials. Verify the served bytes before activation.

The signed artifact manifest
separately carries the approved public HTTPS URL for the actual artifact
archive, with the exact artifact filename at the end of its path. Verify that
public URL and the served artifact bytes through the release approval and
publication readback.

In the protected release environment, set `FDUPDATE_VERIFIER_SHA256` and
`FDUPDATE_PUBLIC_KEY_SHA256` from independent approvals of those files. For
code, set `FDUPDATE_SIGNED_MANIFEST_SHA256` and `FDUPDATE_SIGNATURE_SHA256`
from independent approvals of the signed manifest and signature.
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
2. Qualify the isolated, single-use GitHub-hosted Linux x64 `ubuntu-24.04`
   runner and its Git, Bash, PowerShell, curl and Python 3.11+ environment for
   the exact workflow. Record the observed runner image and toolchain. Inputs
   unpack into a fresh private directory and are removed after staging. The
   staged publication workspace resides on the disposable job VM.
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
   from the signed claims. The default route requires exact server
   identity/target binding and supports deployment without mandatory artifact
   attestation. For the first Linux x86_64 SDK 0.1.0 only, the
   [administrator-confirmed FDEC-343 scope amendment](../../../Tasks/items/operations/FDEC-343-authorize-exact-fdupdate-operating-path/events/20261222T070615Z-01-scope-amended-sdk-repository-access.md)
   authorizes the deployed public repository mode with no server workflow
   binding and no mandatory artifact attestation. Keep the GitHub workflow's
   exact repository, ref, workflow, and environment guards, pinned checkout
   and manifest digests, and detached signature verification. This exception
   covers one independently approved SDK digest on its exact target. Any
   different server policy or publication target requires separate qualification.
4. Commit a reviewed `docs/release/fdupdate/release-manifest.json` for code
   or `docs/release/fdupdate/model-release-manifest.json` for model in the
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
   digest through the protected environment. Use the model-specific exact
   approvals `FDUPDATE_MODEL_APPROVED_SHA`,
   `FDUPDATE_MODEL_APPROVED_MANIFEST_SHA256`,
   `FDUPDATE_MODEL_SIGNED_MANIFEST_SHA256`, `FDUPDATE_MODEL_SIGNATURE_SHA256`
   and `FDUPDATE_MODEL_INPUT_SHA256`. The model uses the shared protected
   verifier, public key, destination and compatibility variables when their
   values also match the independent model approval.
7. For code, set protected environment variable `FDUPDATE_APPROVED_SHA` to the exact
   approved checkout commit and `FDUPDATE_APPROVED_MANIFEST_SHA256` to the
   exact committed manifest digest. Set `FDUPDATE_ORIGIN`,
   `FDUPDATE_PROJECT_KEY` and `FDUPDATE_KEY_ID` through the same protected
   environment. Store `FDUPDATE_PUBLISHING_SECRET` only as a secret in that
   environment and scope it to this repository's publishing credential
   generation. Only the publish step receives this secret, after the stager
   verifies the detached signature and artifact. The publish step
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
server binding and exact ZIP bytes. For an SDK or model retry, confirm that the selected staging run still resolves to those exact bytes. The retry obtains a fresh OIDC token
and keeps the request ID, plan and comment stable. A new dispatch gets a new
request ID. A changed input under an existing request ID conflicts at the
server. The helper does one attempt and uses the original run creation time
for the plan's seven-day validity window.

The staging workflow checks its repository, ref and workflow path, checks out
the exact dispatch commit, reads same-repository GitHub asset metadata,
uses bounded HTTPS curl to fetch the asset, validates the ZIP, uploads the
original file with the pinned Actions artifact action and records its identity.
The publication workflow checks the approved ref and checkout,
resolves a staged SDK or model through the fixed GitHub Actions API and pinned
artifact download action or fetches a directly approved CLI or server ZIP,
then runs ZIP integrity and inventory validation, local SHA-256 and detached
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
powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch <ignored-local-directory>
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
