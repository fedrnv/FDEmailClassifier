# FDTasks 5.15 manual adoption acceptance

Reviewed main `3aeefab4c2f0ba786cd1d2b0b4a26d2f84677712` on Windows with
PowerShell 5.1, Git and Python 3.13. The existing codex claim at
`78069679bc48137ac1de25a65cec83d309d9151a` has no dependencies.
The administrator route returned True. The owner renewed the all-open-items
objective and authorized isolated same-model execution and independent review.

## AC-01 passed

The FDOS file at `a0d35d71818d7d79d1718c8cb64c6e93427cdc85` and
`git rev-parse HEAD:Tasks/tasks_file_structure_v5_15.md` resolved to blob
`afdcf7b8cf798bf5cace0e8fe22d6ca7b7a04202`. The 57663 bytes read with
`git cat-file blob` have SHA-256
`284cb77b3a864bc8fe53b821c26b37cd242b1d59877aa6cedda7a65ca2aaa501`.
Compared each readiness-v2 rule file, the immutable task, readiness and
archive checkpoint to the published blob and digest. Resolved the local
links in AGENTS, DEVELOPMENT, Tasks/AGENTS, FORMAT, README, adoption and
lifecycle history. Checked the developer manifest and compared the
accepted task, Epic, ledger, policy and prior lifecycle paths to
`e031e49f5365cd6914375a8ae793f13a835e061f` for changes to existing history.

`scripts/validate_tasks/repository.ps1 -AsObject` passed on the reviewed base.
The projection had 236 records and 30 open items including this correction.
FDEC-353 restored the original membership. Continue to revalidate rules,
dependencies and ownership at each dispatch. Native admission stays at 5.6.
The manual review leaves automatic native dispatch outside qualification.

## AC-02 passed

`git ls-files -- ":(icase)Local/**"` and the published tree contained zero
Local paths. Checked root anchoring with `git check-ignore` and inspected
`git worktree list --porcelain`. Retain the FDEC-343 checkout with local
differences and the FDEC-351 checkout with ignored data. The administrator
inventory covered 53225 files before the final pruning pass.

The owner-approved FDFiles project folder FDEmailClassifier was readable.
Compared the four downloaded manifests to [the checkpoint](archive-checkpoint-v1.md)
and verified the sizes and SHA-256 of all eight small downloads. For FDEC-346
checked the remote ZIP entry and manifest against the prior range download,
then rehashed the 474520315-byte local ZIP as
`aeea6ee6297f4cf364d2c90a51c3caaea6a77862981058b9458a2fbdffbae0d2`.
Retain the original signed input, plan and recovery records pending FDU-304.
Its [plan check](https://github.com/fedrnv/FDUpdate/blob/00901988bb760a5641ef82eba5818319818667a8/Tasks/items/maintenance/FDU-304-original-publication-after-504/evidence/20270102T031955Z-original-plan-verification.md)
confirms expiry. A recovery decision and separate operator authority are required.

The owner confirmed external cleanup. FDEC-036 tools was already absent.
Removed the verified FDEC-032 scratch and four archived FDEC-058 captures.
After checking provenance, contents, paths and applicable use, removed
two duplicate pinned source clones, 58 FDEC-343 Rust intermediates and the
closed FDEC-324 converter environment. Confirmed absence and reconciled
32 stale entries. The six remaining inventory entries protect mixed audit
tools, the negative checkout with differences, a distinct technical fixture,
recovery tools, the FDEC-020 replay environment and stock model inputs.
Keep the FDEC-025 verifier patch as recovery evidence.

Local cleanup journal SHA-256
`3efe9ae7b266d4a57bc0a7cec9b80eebd08d3028bdd1bc8f23a73ba1bb38e571`.
Retained-path inventory SHA-256
`ee67f3fad6f7068c42072c18d3ce9cb89dc41682ddbf028842932e816c6c8774`.

## Independent review

Accepted by isolated reviewer `review_fdec352` on the exact reviewed main.
The reviewer had no implementation, publication or cleanup role. The review
covered 17 file hashes and Git identities, 30 links, both ignore forms with
case-sensitive matching, membership and rejection of an altered membership
digest, append-only history and `git diff --check`. The reviewer relied on
the coordinator for upstream and archive readbacks, external cleanup and the
repository run. No blocking findings. The review covers this manual adoption.
