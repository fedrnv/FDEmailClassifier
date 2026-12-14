# Public benchmark publication review v1

The current [machine-readable status](../../benchmark/reports/availability-v1.json)
is **insufficient_data**. The project has no approved public evaluation run.
The checked-in [software fixture pack](fixture-pack-v1.md) exercises the CLI
and integrity checks. Its predictions and repeatable arithmetic are software
checks. They provide no measured model quality.

## Method and coverage

1. Admit an exact independently authored synthetic corpus using the [corpus
   contract](corpus-v1.md), the [authority schema](../../benchmark/spec/authority-v1.schema.json)
   and the documented [pack checker](fixture-pack-v1.md). Resolve provenance,
   consent where applicable, evaluation rights and fixture redistribution for
   the exact bytes. Document applicable notices. The repository's
   [commercial use policy](../legal/COMMERCIAL_USE_POLICY.md) treats data
   permission, training and weight distribution as separate decisions.
2. Freeze the corpus, annotations, intended scope, model bytes, runtime,
   inference settings and environment. Verify complete training lineage for
   the target, including exact source, content, near-duplicate and thread
   separation. Obtain fixed independently reviewed predictions and reproduce
   results with the [offline evaluator](evaluator-v1.md) and its
   [Rust CLI](../../benchmark/runner/Cargo.toml). Keep input files, case-level
   evidence and the evaluator's local-only output in the protected workspace.
3. Have a separate reviewer prepare the narrow public report from the measured
   run evidence and inspect the exact redistribution package. Release only
   independently reviewed synthetic fixtures and their required notices.
   The [consented private cohort](private-adapter-v1.md) requires its own
   separately approved aggregate process. Pseudonyms, case IDs and individual hashes can remain
   linkable. Review both the fixture package and report for disclosure,
   including inference from aggregate results and comparisons across releases.

The v1 report can summarize one synthetic cohort with assessed topical gold
for every reported case. Its sole metric is the evaluator's overall topic
micro F1, expressed in integer millionths using nearest-integer rounding.
The evaluator pools true positives, false positives and false negatives
across the canonical topics and treats missed gold positives on unknown or
abstained predictions as false negatives. The reviewer must verify the
exact support and metric against the protected evaluator evidence and may
withhold the report when support or disclosure is insufficient. The command
checks the minimum case count specified in the exact disclosure decision.
The first public summary includes one overall metric. Keep complete measured
results in protected evidence for independent review and any later separately
approved report format. This summary includes no class, language, security,
source or other breakdown. A count threshold alone does not establish
disclosure safety, representative sampling or quality.
The result applies only to the evaluated synthetic cohort, model bytes and
environment. It cannot support claims about modern real email, languages,
security events, latency or calibration.

## Offline dry run

Use Windows PowerShell from the repository root. The command with no arguments
emits the exact versioned availability status, followed by a line break.

    powershell -NoProfile -File scripts/benchmark-publish/Review-BenchmarkReport.ps1

For a prepared candidate, obtain the current approval-document SHA-256 from
the authorized operator through a protected channel independent of the
submission. Use absolute Windows paths to ordinary files on a fixed local
drive, with operator-controlled non-link parent directories. Keep the approved
inputs stable throughout review.
Keep the approval and underlying evidence outside Git.

    powershell -NoProfile -File scripts/benchmark-publish/Review-BenchmarkReport.ps1 -Report <report> -FixturePack <pack> -Approval <approval> -ApprovalSha256 <trusted-pin>

The command verifies the exact report and fixture package bytes against
the approval. JSON inputs are capped at 16 KiB each and the package at 64 MiB.
The package already contains the reviewer-approved redistributable fixtures
and their notices. The command reads its digest without unpacking it. Success
emits a fixed review status and creates no files. Failure exits 2 with a fixed
diagnostic and empty stdout. The separate local software checks use the
explicit software-fixture profile and emit only a software-test status.

### Candidate report

Use compact JSON on one line, UTF-8 without BOM, followed by one LF. Use the
following exact field order and types. There is no free text or nested metadata.

| Fields in order | Value |
| --- | --- |
| schema | fdec-public-benchmark-report/v1 |
| status | measured |
| purpose | public_evaluation |
| cohort | synthetic |
| corpus_sha256, model_sha256, environment_sha256 | Lowercase SHA-256 of exact release-cleared corpus manifest, model artifact and frozen environment manifest respectively. Keep the environment manifest free of private paths, credentials and identifiers. |
| case_count | Integer assessed cohort size, at least the approved minimum and at most 10000 |
| topic_micro_f1_millionths | Integer score, 0 through 1000000 |
| limitations | synthetic_cohort_only |

The no-argument status is the other v1 public report form. A candidate in the
software-fixture profile uses status and purpose software_fixture_only and
software_fixture respectively, for local checking only. A raw evaluator
report has a different schema and fails candidate review.

### Protected approval

Supply compact JSON in the following exact field order, UTF-8 without BOM,
followed by one LF. Timestamp integers use UTC Unix seconds. Digests use
64 lowercase hexadecimal characters.

| Fields | Required meaning |
| --- | --- |
| schema, profile, decision | fdec-public-benchmark-approval/v1, public_evaluation, approved_for_offline_review |
| issued_at_unix_s, expires_at_unix_s | Current review window, inclusive issuance and exclusive expiry |
| minimum_case_count | Integer, 1 through 10000. Use the minimum authorized by the exact independent disclosure decision. |
| report_sha256, fixture_pack_sha256 | Exact candidate report and redistribution package bytes |
| evaluation_evidence_sha256 | Protected evidence binding the admitted corpus, exact evaluated model, environment, runner and reproducible measured result to the proposed summary |
| source_rights_sha256 | Protected source evaluation rights decision |
| redistribution_review_sha256 | Protected exact fixture/notice redistribution decision |
| disclosure_review_sha256 | Protected verification of supported scope, cohort size, release comparison and safety of the exact report and package |
| operator_decision_sha256 | Current offline review approval for the exact above scope and artifacts |
| corpus_sha256, model_sha256, environment_sha256 | Exact identifiers matching the candidate and reviewed run |

Resolve these records and verify the rights, protected evidence, byte identities
and approval state before supplying the pin. Withdraw the pin if any evidence or
approval changes. A digest establishes identity within the trust boundary.
The command does not obtain, interpret or approve source rights or disclosures.
When no candidate is approved, run the availability command and keep any
detailed denial or source identity in protected evidence.

### Destination authorization

Reverify current permission and exact bytes again before any publication.
Obtain separate authorization for the exact GitHub destination, reference and
artifacts and for each proposed website or FDUpdate link and its target. Confirm
the reviewed endpoint and the bytes it serves before making a link public. Use
the existing website acceptance and deployment process. The
[FDUpdate preparation](../release/fdupdate/README.md) remains subject to D007,
D008 and FDEC-050 qualification, and FDEC-052 authorization. This dry run has
no release entry point, staging slot in FDUpdate or network access.
