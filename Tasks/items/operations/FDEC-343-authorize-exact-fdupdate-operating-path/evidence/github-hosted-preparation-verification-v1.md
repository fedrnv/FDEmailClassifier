# FDEC-343 GitHub-hosted preparation verification

The FDEC-343 manual FDTasks 5.13 claim is published at
`ac591a9909d65c15f5f8e8d50404bff0451a1010`. The independently reviewed
source-only tree is `8735dd115c8677aee4dac636366cf76764c62db9`.
The claim binds the accepted D007 and D008 evidence, parent and dependency
states and the exact rule sources. The scope change preserves the immutable
task and all prior events and evidence. Native 5.13 remains unqualified.

| Reviewed input | SHA-256 |
| --- | --- |
| Dormant hosted workflow template | `10b97cdf2d5b93b8a400825f8a507ea8285efed9202f21bb209b841c27c6fd85` |
| Hosted input transport and extraction script | `1d8b7494e944f614b3fdfe6dade0d88fafe301b7fdeddecfae4c4abb8af1dd2b` |
| Unchanged Stage-Release.ps1 | `ad212061fae2cbccaf9441b174764955e94bd49a39d1b919828cb332c21ef35b` |
| Unchanged upstream publisher from FDUpdate `08eb43300c7052902f57b722586ba7e564009e9f` | `b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08` |
| Local Windows FDEC-051 fixture verifier from `7238e151ea02d202c99c3e521fee09f41840de9a`, Rust 1.98.0 | `1eaca0ae9dd58b154abc2026d3a10769b6584ba44ec7838585a7fc31b0206aca` |
| FDTasks 5.13 lifecycle | `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` |
| Repository rules | `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8` |

## Local results

Commands used an owned LF Windows worktree and ignored project scratch.
All publication and transport fixtures used synthetic data and mocked
network exchanges. No production verifier binary or signing key was admitted.

| Check | Result |
| --- | --- |
| `powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch <ignored-local-scratch>` | PASS. Exact HTTPS host and URL, status and curl failure, archive digest, expected inventory, path traversal, duplicate, missing, link and oversized entry boundaries. |
| `python -B scripts/fdupdate/test_publication.py --upstream <FDUpdate-checkout> <ignored-local-scratch> <Windows-FDEC-051-verifier>` | PASS. Synthetic SDK ZIP feeds the existing signed stager and mock HTTPS publisher. SDK, CLI, server and separately admitted model fixtures passed scoped upload, lost-response retry, conflict and receipt checks. Expected signature and identity failures were rejected. |
| `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1` | PASS. Reviewed dormant/installed inventories, transport working-byte and indexed-blob mismatch, and existing build/cleanup checks. Installed copies were local fixtures and removed. |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS. Canonical repository graph, immutable baseline, requests and hosted workflow boundary. |
| `git diff --cached --check` | PASS. Source-only tree contains no changes under `.github/workflows`. |

Independent source-preparation review in the coordinating FDEC-343 context
accepted the exact source-only tree listed above. The reviewer did not
implement or edit the tree. The review matched the workflow identity, input
ZIP validation, signing and publish ordering, staged template and script pins,
and local fixture coverage. That review assessed preparation only. A later
activation review must bind the exact installed bytes and production operands.

## Operational restart

The readback covered the GitHub `fdupdate-release` environment identifier
`31625923372`, the sole branch deployment policy for `main` and the presence
of the environment secret by name. Restart FDEC-343 when the authorized
FDUpdate administrator can read back the exact public project, current
credential binding, repository/workflow/ref/environment restrictions,
supported provenance mode and the approved target tuple. The proposed SDK
tuple is `fdemailclassifier/sdk/linux/x86_64`. Its live registration remains
unverified.

Activation further requires the exact separately approved version, license and
release evidence, approved public SDK archive URL and bytes, trusted signing
inputs and Linux verifier, immutable runner-input ZIP URL and digest, runner
qualification and independent activation review. The owner selected a Linux x86_64 SDK archive containing the compiled shared
and static FFI libraries, headers and notices, with the public download hosted
by FDUpdate. The exact binary inventory and byte-level approvals remain release
inputs. The administrator must confirm an eligible, precomputable public
artifact URL that ends in the actual filename, as required by the existing
FDEC-051 signed manifest. The documented FDUpdate release ID and SHA-256
download path alone does not provide such a filename-bearing URL.
The template remains dormant. No workflow was installed or dispatched, and
no SDK was issued. FDEC-344 remains dependent on FDEC-343.

Synthetic staging and rollback fixtures clean up after their checks. The review
tree and its verification summary remain available through the published bytes.
