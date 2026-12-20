# FDEC-052 D008 local closure verification

**PASS — AC-01 and AC-02.** The exact published candidate and same-owner
resumption is `ca820306fd8fcfbccf3391cba33e4a4f7b265c47`, tree `9e63ec63d9d243bb77bc61f1a3c1bd94967adf8d`. The current governing
policy, repository rules, amended AC-01 and unchanged AC-02 inputs
are hash-bound in the accompanying closure readiness. No product file
changed in this resumption or closure.

## Exact input comparisons

Ran `git diff --exit-code <checkpoint> HEAD -- .github/workflows scripts/fdupdate docs/release/fdupdate scripts/release scripts/build/workflow-policy.ps1 docs/release/rollback/test-workflow-policy.ps1 rust-toolchain.toml`
for each of the three checkpoints in the matrix below. All passed. Used
`git merge-base --is-ancestor` for ancestry, `git log -1 --diff-filter=A`
and a path-limited `git diff --exit-code` to verify each proof remained
unchanged since publication, and `git hash-object --no-filters` against
`git rev-parse HEAD:<path>` for exact current LF checkout inputs. Git
2.45.1.windows.1, Windows build 26100.33650, Windows PowerShell 5.1,
CPython 3.13.17 and Rust 1.98.0 were present. The adopted policy and
recorded fixture tooling versions match the recorded fixture basis. Historical
fixture results are individually reused where the applicable inputs match.

| Current path | Git blob | SHA-256 |
| --- | --- | --- |
| `docs/release/fdupdate/fdupdate-release.yml` | `4c697c9ca2137329c9b5afec1f79d37d46672e0e` | `24ed163ea4169c3e913f91f65e4c2ae301f78d904cea0265429ff37c16ef3fda` |
| `docs/release/fdupdate/Stage-Release.ps1` | `d0f97353ad8f7e6cae4564b61dfc14431ac87f4e` | `ad212061fae2cbccaf9441b174764955e94bd49a39d1b919828cb332c21ef35b` |
| `scripts/build/workflow-policy.ps1` | `f1fcd8e0a8c18e7866a56f59201546ca84ab449c` | `87fc5c02c7beba81f3a9c92cbaef05798f2ed77b38096e66acd3d183177fce3c` |
| `docs/release/fdupdate/README.md` | `13fc3a55205c9de200eb196a57e6458ea81f5911` | `55b126dd6d4e9bcc929028b33cca0d6ad6ebb59c3c654df319f954ae6357c5be` |
| `docs/release/fdupdate/Test-StageRelease.ps1` | `9ee5582e4b16d78fc3770f9ae58dff4e8775ae05` | `e4fe34a0d046a8a40a5a04aa22a6be9eb340e996fc03bfb947515f2a9c085889` |
| `scripts/fdupdate/test_publication.py` | `a2f6edb43fd332a92624facc97a68ee3b8ab12e4` | `58751cf80021691c6c863fd2a98c14930f603ffd3c890555f5651709f57e3743` |
| `scripts/release/Cargo.lock` | `946ec895b987e49c35a88fbd055e514c7367d1ce` | `d366e41eb7ed8c6bb83636ce1c0db95f2da5a864c34351980226f6b81b8984d2` |
| `scripts/release/src/main.rs` | `400a63a7b3d39d67d6a090803beff44fd4b2012a` | `c303c708f386e53fc286314fd7aed55372c1640f7abbac51057c4ad3a11bcb68` |
| `scripts/release/src/manifest.rs` | `3dd82d297419445e3f4f010b03e01696ef5c2460` | `5a2cca68039e09178998a1f62c83767b12f9cf45fe24453fbfdc80c25822a879` |
| `docs/release/rollback/test-workflow-policy.ps1` | `e120f22faff5a950b5c1cb7c85ffec29b135ee79` | `f8e724ec908c54f134c60af291c39bded953c3aed0a2ef3b997ea7f77bff5729` |

FDUpdate was read by Git object ID from the local checkout without changing its
worktree. The exact upstream revision is
`08eb43300c7052902f57b722586ba7e564009e9f`, tree
`ce9e6ee044ead628c6e44c6f2beba8b4a5a36fc8`. Used `git cat-file blob`
and binary SHA-256. The publisher blob is
`a3fe66d84a11b0f0091c4ec2e7842956c0837088` with SHA-256
`b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08`.
The original Cargo lock, Cargo configuration and FDTasks 5.7 policy
digests matched the backend proof. The exact upstream gateway,
publication scopes and repository keys fixtures respectively hash to
`779cfbf077428a7413f661de685135c5a546579f566087b37c3f15cd1c4a425a`,
`f080f298a26d79b9fa2f69c9ba0af716fb064c8256c7f6cf58063298609e2dff` and
`4fd0206692979b87f3b9ada6ab8382d7cd5829087a78523078cec5023274682c`.

## Local acceptance matrix

| Criterion | Bound checkpoint and result |
| --- | --- |
| AC-01 dormant and signed stage | [Dormant graph proof](dormant-hosted-graph-verification-v1.md) at the `d57f6598059983dee6ef880be9f1d5e89ac58e6b` source. The policy fixture validated exact recipe admission and rejected unauthorized workflow shapes. The production verifier and strict stager accepted the four SDK, CLI, server and separately admitted model fixtures signed with local synthetic authority. The isolated pinned helper used synthetic OIDC and mock transport. |
| AC-01 exact SDK handoff | [Offline SDK proof](exact-sdk-offline-publication-v1.md) at `6ab24ef641ff32b1c7b058e76873290994a28bc1`. Its mock peer checked the staged archive size/digest through the multipart plan and asset, and lost-response replay returned the same request and receipt with a fresh token. |
| AC-01 backend/API | [Pinned backend proof](pinned-fdupdate-backend-verification-v1.md) from owned resumption `9959b8c6f570e85531651b0e6b3b431bacca2684`. Six official registry and one directly affected official gateway tests passed against pinned fixture source. Exact synthetic target authorization, signed storage, retry receipts and persistence after gateway reopen passed. The private in-process fixture used distinct synthetic assets. |
| AC-01 public code terms and model admission | Inspected the unchanged release README, example manifest, stager, template and fixture. The documented and mocked code comment says the code is free of charge and commercial use is allowed under applicable license terms. The stager requires code license evidence and null model fields, or two distinct model rights/admission references plus separately protected exact approved model digest. It cross-checks the signed license evidence and model admission against the approval. Public presentation and reviewer-controlled eligibility remain operational inputs. |
| AC-02 fail-closed and preserved state | The three bound proofs cover missing or mismatched approval, case-insensitive reserved filenames, untrusted signature/key, signed manifest mismatch, model rights/admission failures, wrong FDUpdate target tuple/ref, stale credentials, changed retry and bad receipt. The same-length SDK byte change failed before handoff, the partial stage was removed, and the original archive and receipt were preserved. The backend rejected invalid/scoped writes while preserving prior state. |

Read-only length and SHA-256 over the retained code-only archive confirmed
330489 bytes and digest
`97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f`,
with outer receipt SHA-256
`d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae`.
Its immutable producer is `93dbbe9d360fa11cb92713390ecc991c2fd5d85b`,
and the FDEC-053 audit context binds the same producer, archive and receipt.
The producer recipe is unchanged. Current source-only differences from that
producer are the ignored local anchor and the FDEC-053 checksum utility's
scratch placement and its documentation. The checksum utility is outside
the FDEC-052 runtime graph, and its changes do not affect the frozen bytes
already exercised by the publisher. FDEC-053 acceptance and disposable
paths remain separately owned.

## Publication boundary and cleanup

Static inspection confirmed the exact manual-dispatch-only dormant YAML,
repository/ref/workflow/approved SHA guard, immutable checkout action pin,
nonpersistent checkout credentials, exact committed recipe/approval
validation, signature and integrity verification with pinned trusted inputs,
one-target handoff, and `python3 -I -S` entrypoint to the pinned standard
library helper. The local acceptance harnesses are unreachable from the
template. `git ls-tree -r --name-only HEAD -- .github/workflows` returned
only `build.yml` and `cleanup.yml`; the real release approval manifest was
absent. No hosted dispatch, production provisioning, real signing or
credentials, external destination call, actual inference, model acquisition,
license grant or shipment occurred. Public activation and real issuance
require the separate D016 operating, code and model tasks. FDEC-056 and
FDEC-057 remain the D008 gate and independent review.

Read-only `Test-Path -LiteralPath` confirmed prior disposable paths
`local/f52-signed-route/target`, `local/f52-signed-route/run`,
`C:/GitHub/f52sdk`, `C:/GitHub/f52-_qwmgcjo` and
`local/f52b-c56630cc` are absent. The separately preserved historical
checkout `local/f52-signed-route/repo` was left in place. This turn created
one owned project-local detached worktree for exact LF record publication.
It is the sole pending cleanup after exact remote ledger and closure
readback; no new fixture or build directories were needed.
