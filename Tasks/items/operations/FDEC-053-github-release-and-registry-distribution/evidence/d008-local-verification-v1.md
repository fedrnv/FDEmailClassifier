# FDEC-053 D008 local verification

**PASS — AC-01 and AC-02.** The exact published same-owner candidate is
d4efffa29fd9138a76684c369da1594c7097b966, tree 50ee17e544e4e6483d7e051383f4eb76238df6c7. Current governing policy, effective AC-01, existing AC-02,
affected source files, and immutable proofs are hash-bound in the accompanying
closure readiness. This task delivers the FDEC-342 local distribution result.

## Exact artifact and current inputs

A read-only Python 3.13.17 tar inspection over the retained archive confirmed the
330489-byte archive SHA-256
97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f and the outer
SHA256SUMS receipt SHA-256
d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae.
The outer receipt names the same archive and digest. The tar contains 111
directories and 213 regular files in one root with unique case-insensitive
paths. Checked every one of the 212 sorted inner checksums, compared all
210 tracked payloads directly with the frozen producer's Git blobs and read
back the original artifact bytes. The first inspection assertion omitted the
recipe's literal ./ prefix in inner checksum paths. Matching that prefix and
rerunning the read-only inspection resolved the assertion. The two training paths are the tracked
prompt build input and synthetic boundary fixture. The exact source allowlist,
member and notice evidence excludes weights, private email, datasets, secrets,
compiled libraries, and vendored third-party code.

The producer SHA is 93dbbe9d360fa11cb92713390ecc991c2fd5d85b, tree
05eff02c94ec3fda59e0da58b29c93488ab98526. The archive includes Apache-2.0
LICENSE, NOTICE, the earlier dependency notices, the FDEC-036 and FDEC-328
audit records, the dependency inventory and the Cargo supply-chain review.
The draft notice and policy preserve free distribution and commercial use,
including commercial FDFiles integration under applicable license terms.
Separate model and dataset review governs potential later issuance.

Used git merge-base --is-ancestor for the frozen producer, predecessor
native producer 7ba446f9413e59d9560e8093b244c29957d00eab, signed fixture
implementation be7081ea24279c8509016dce3522420012037139, and checksum
verifier implementation 6b9f1cac7fa1711d6ca240fe9a4d8e8650a516a1.
Used git diff --exit-code for the package, signed verification, registry
contracts, and operator checksum scripts and guidance on their corresponding
checkpoints. Compared each retained proof to its introduction commit using
git log -1 --diff-filter=A and a path-limited git diff --exit-code. Checked
the principal LF working bytes with git hash-object --no-filters against
the HEAD blobs. Current environment was elevated Windows, Git
2.45.1.windows.1, Python 3.13.17, and Node.js 24.22.1.

## Bound results

| Criterion | Exact evidence and outcome |
| --- | --- |
| AC-01 deterministic archive and compatibility | [Linux SDK audit context](linux-sdk-audit-context-v1.md) records two independent ext4 assembly runs, byte-identical archive output and strict inner checksum verification. [Native Linux verification](linux-sdk-native-candidate-v1.md) covers the Ubuntu 24.04 x86_64 Rust 1.98.0 workspace, portable llama.cpp smoke and Linux C ABI v1. The native producer versus exact archive producer non-task diff is the packager's audit-doc additions. The current proof retains the same functional payload, Cargo inputs, native pin and schemas. |
| AC-01 current checksum utility | [Verifier scratch proof](linux-sdk-verifier-scratch-v1.md) records exact reproducible producer bytes with the current source, default two-argument and explicit three-argument usage, local root and descendant with a space, outer and inner integrity, and local scratch disposal. |
| AC-01 archive and signed distribution | [Linux SDK audit context](linux-sdk-audit-context-v1.md) binds the actual archive to both offline dry-run modes, with synthetic signing authority, exact digest and length, approved compatibility strings as fixture inputs, and issuance disabled. Archive-only registry fields were explicit null. |
| AC-01 GitHub and registry contract | [Signed offline preflight](signed-preflight-blocker-v1.md) records 20 baseline checks and 16 signed subtests against the same release verifier source, lock, dry-run CLI, fixture suite, and public-distribution procedure. These cover the synthetic GitHub Releases, crates.io, PyPI, and GHCR candidates, their full signed artifact inventories and compatibility plus evidence references. Both modes disabled issuance. |
| AC-02 explicit rejection and preservation | The exact archive proof covers a wrong outer receipt, modified detached signature and same-length changed bytes even with a refreshed unsigned receipt. The checksum proof covers wrong digest, outside-base and symlink escape, nonexistent scratch and unavailable commit, with owned scratch removed. The contract suite covers approval/signature/key/signed identity errors, missing or changed data and foreign or malformed targets. Applicable fixtures report rejection without partial output or unsafe state changes. |

The focused checkpoint suites were reused against exact verified inputs.
Historical native evidence applies to model-free compatibility on the stated
host. Registry fixtures prove the local contract. D016 FDEC-347 and FDEC-348
own artifact-specific production review, actual authorized GitHub Releases
and applicable registry issuance, including separate destination approvals.
D008 FDEC-056 and FDEC-057 remain the targeted gate and independent review.

## Cleanup and publication scope

Both formerly residual project-local paths
local/fdec053-checksum-verifier and
local/fdec053-sdk-ae73d47f1b313f64c0dc181f2d214dbc were already absent before
resumption, and read-only checks confirmed their absence during verification.
The retained content-addressed archive and receipt were preserved. Current
verification read bytes in place and used no additional build or fixture
directories. The single new owned detached worktree is reserved for exact
closure and allocator readback, followed by ordinary guarded removal.
No release, tag, registry upload, hosted workflow, external storage access,
live FDUpdate operation, real signing or model access occurred.
