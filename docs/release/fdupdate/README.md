# Manual FDUpdate workflow template

Keep [fdupdate-release.yml](fdupdate-release.yml) here until D007 security and privacy acceptance and D008 activation qualification. FDEC-050 owns the build/package matrix and hosted command-graph qualification. FDEC-052 owns publication integration and release verification. This local preparation supplies neither approval.

## Build and handoff

For the initial Linux x86_64 Rust SDK source artifact, use the already verified FDEC-323 recipe from the exact published assembly source:

```bash
bash scripts/package/rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 /absolute/output/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz
```

The expected result is 287268 bytes and SHA-256 `5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`. The trusted builder may be local or a future qualified FDEC-050 producer. The release job consumes a single package from the fixed read-only runner inbox `/var/lib/fdec-release/inbox`. Provision the inbox out of band from the verified output before dispatch. The workflow performs no package acquisition, model conversion, training or artifact discovery. The model slot expects `fdemailclassifier-model-linux-x86_64.tar.xz` and independently approved bytes. The 543424688-byte stock package exceeds the 536870912-byte FDUpdate limit and is ineligible.

Provision /var/lib/fdec-release/publisher/fdupdate-publish.py from an authorized FDUpdate checkout. On Linux, write the exact Git blob to a new trusted local file and verify its digest before installing it read-only:

```bash
git -C /authorized/path/FDUpdate show 08eb43300c7052902f57b722586ba7e564009e9f:docs/examples/github-actions/fdupdate-publish.py > fdupdate-publish.py
printf '%s  %s\n' b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08 fdupdate-publish.py | sha256sum --strict --check
```

The staging step verifies the publisher digest before and after the copy. The workflow needs no cross-repository download or credential.

## Activation and authorization

1. After D007 and D008 acceptance, install the template at exactly `.github/workflows/publish.yml`. GitHub signs this workflow path for publication. The stager also copies its exact committed bytes into the isolated publisher workspace at the upstream helper's expected recipe path, .github/workflows/fdupdate-release.yml. This compatibility copy never enters the checkout's active workflow directory. The template proposes one Linux x86_64 target per dispatch. Confirm the registered product/component mapping with the FDUpdate administrator.
2. Use an isolated, single-use Linux x64 runner in a runner group restricted to the approved repository and workflow, with Git, PowerShell and Python 3.11+. Mount the inbox and publisher directory read-only with trusted, non-link parent directories. Dispose of the runner and its workspace after each attempt. A retry of the same dispatch must restore the exact same inbox bytes.
3. Protect the `fdupdate-release` GitHub environment with required reviewers, prevention of self-review and a main-only deployment rule. Have the administrator bind the FDUpdate repository to `fedrnv/FDEmailClassifier`, the exact workflow ref on `refs/heads/main`, and this environment. If the deployment cannot enforce that exact binding or requires provenance attestation, qualify and review the missing mechanism under FDEC-052 before activation. The pinned publisher implements the mode with no required artifact attestation.
4. Commit the reviewed `docs/release/fdupdate/release-manifest.json` using [manifest.example.json](manifest.example.json) as the shape. Record the artifact producer commit in `package_source`, the approved version, exact bytes and SHA-256, and the SHA-256 identifiers of the approved D007 security/privacy evidence, D008 qualification evidence and operator decision. Keep private approval records in the authorized evidence store. The reviewer must resolve each identifier and verify that the decision covers this exact release; the stager checks identifier shape and binds the manifest digest. For a model, use a separate manifest/dispatch and record distinct exact-artifact admission and redistribution-rights decisions in `model.admission` and `model.rights`. For SDK use `model: null`.
5. Set protected environment variables `FDUPDATE_APPROVED_SHA` to the exact release workflow checkout commit and `FDUPDATE_APPROVED_MANIFEST_SHA256` to the exact committed manifest bytes. For a model dispatch set `FDUPDATE_APPROVED_MODEL_SHA256` to the independently approved artifact digest. Set `FDUPDATE_ORIGIN`, `FDUPDATE_PROJECT_KEY` and `FDUPDATE_KEY_ID` through the same protected environment, and `FDUPDATE_PUBLISHING_SECRET` as its secret. Clear or rotate authorization after the approved dispatch as directed by the operator. Server signer keys and installation credentials stay outside this workflow.

The stager confirms the manifest and installed workflow have the exact bytes at the approved Git HEAD, copies the named package into a new workspace directory, verifies the staged length and digest and writes the deterministic `FDUPDATE_PUBLICATIONS_FILE` target list. The publisher builds the plan from these staged bytes, checks the GitHub run through its API, obtains OIDC audience `fdupdate-server`, and posts one plan and artifact using the environment secret. The same dispatch/run ID, target, version and comment produce a stable publication request ID. Keep inputs and approval fixed on retry. Inspect the FDUpdate receipt or authorized audit records before a new dispatch after an uncertain result.

Reachable workflow stages are Bash ref checks, pinned checkout, PowerShell identity/schema/package checks and staging, local SHA-256 verification and staging of the pinned upstream publisher, then Python publisher API/OIDC/receipt handling. None run product tests. The publisher is [FDUpdate revision 08eb43300c7052902f57b722586ba7e564009e9f](https://github.com/fedrnv/FDUpdate/tree/08eb43300c7052902f57b722586ba7e564009e9f/docs/examples/github-actions). Recheck the transitive graph and server contract at activation.

Local synthetic staging checks run with `powershell -NoProfile -File docs/release/fdupdate/Test-StageRelease.ps1 -CanonicalPublisher <exact-local-publisher-file>`. The upstream publisher's `test-publisher.py` exercises its mock HTTP contract locally. Neither invokes a release workflow or an FDUpdate service.
