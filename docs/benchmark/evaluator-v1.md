# Reproducible benchmark evaluator v1

The Rust CLI scores a frozen prediction artifact against one admitted corpus.
**Public and private real evaluation availability is insufficient_data.**
The supplied example exercises software only. The runner reads metadata and
predictions, writes an aggregate JSON line, and has no inference, dataset
download, training, calibration fitting or publication entry point.

## Run locally

Build with the repository's Rust toolchain, locked dependencies and an
operator-managed temporary Cargo target directory.

```text
cargo build --locked --offline --manifest-path benchmark/runner/Cargo.toml --target-dir <managed-temp>
fdemailclassifier-benchmark CORPUS_JSON AUTHORITY_JSON SCOPE_JSON SCOPE_SHA256 PREDICTIONS_JSON PURPOSE
```

Use absolute paths to ordinary local files in an operator-controlled workspace.
The operator obtains the scope SHA-256 from the independent current reviewer,
outside the submitted files. Keep the four inputs stable throughout the check.
Use restricted directories and an approved local terminal and capture policy.
Keep private inputs, command arguments, process telemetry and report output
inside the protected scope. This includes small cells in any report. Separate
publication and disclosure review belong to FDEC-084.

A successful command writes exactly one UTF-8 JSON line using schema
"fdec-benchmark-report/v1". An admitted report identifies its purpose and
cohort and has local-only scope. With no arguments the runner
reports an empty availability result with status `insufficient_data`.
A rejection exits 2 with a fixed stderr code and empty stdout. The caller should
treat a failed write or an incomplete JSON line as failure. For reproducible
bytes, reuse exact inputs and the same locked runner executable. There are no
report timestamps.

To reproduce the published software example in PowerShell, set its four paths
relative to the repository root before passing them as absolute names. Preserve
the exact UTF-8 and LF fixture bytes. The sample pin is published separately
below for the frozen fixture.

```powershell
$pack = Join-Path (Get-Location).Path 'benchmark/fixtures/software-pack-v1'
$run = Join-Path (Get-Location).Path 'benchmark/runner/tests/fixtures'
fdemailclassifier-benchmark "$pack/corpus.json" "$pack/authority.json" "$run/scope.json" eac0c8494ab22dcee24641f3907fd3efbfc0e66f2fc50534e4c21727ed1b7c49 "$run/predictions.json" software_fixture
```

These predictions were hand-set against the published Codex-authored software
pack for a deterministic check. The model, evidence and configuration digests
in the example identify invented technical inputs. The published fixture has
no assessed security gold or measured latency. Unit-range arithmetic,
security, timing and other cases with known answers are exercised by the
[direct CLI tests](../../benchmark/runner/tests/cli.rs) using invented inputs.

## Input contract

All digests are 64 lowercase hexadecimal characters. Scope and predictions
are versioned JSON objects. Case IDs are opaque and match the exact
[FDEC-095 corpus contract](corpus-v1.md). Supply the corpus and authority
documents unchanged. The scope pin binds the exact scope bytes. The scope
binds the [FDEC-095 purpose and target](corpus-v1.md), exact corpus and
authority digests, exact independently reviewed prediction bytes, and exact
configuration digest.

| Scope field | Meaning |
| --- | --- |
| `schema` | `fdec-benchmark-run-scope/v1` |
| `corpus_sha256`, `authority_sha256`, `predictions_sha256` | Exact file bytes |
| `target_sha256`, `config_sha256` | Exact classifier artifact and frozen prediction configuration, or technical fixture identities |
| `purpose` | `software_fixture`, `private_evaluation` or `public_evaluation`, also selected explicitly in the command |
| `evidence.kind` | `software_fixture` for technical tests and `model_prediction` for admitted evaluation |
| `evidence.review_sha256` | Protected review of the exact purpose, generation, inputs, model and configuration, predicted coverage, and data handling |
| `evidence.issued_at_unix_s`, `evidence.expires_at_unix_s` | Required for evaluation scope, absent or null for a software fixture. UTC integer seconds. Start inclusive, expiry exclusive |
| `evidence.probability_evidence_sha256` | Required when any probability object is present. Binds reviewed event definition and probability origin |
| `evidence.timing_evidence_sha256` | Required when any elapsed measurement is present. Binds reviewed device, runtime, phase, sampling conditions and exact values |
| `languages` | Optional object containing `review_sha256` and `cases` with one `case_id` and `language` per reviewed case |

The reviewer checks purpose, current rights and consent with the source
holder, redaction and handling where applicable, the current exact FDEC-095
authority, model lineage completeness, target bytes, scoring artifact
provenance and independent reproduction evidence. Record the model/exporter
and configuration, output schema, inference procedure, and which corpus
payload bytes produced each row in protected evidence. Keep current pointers
under the reviewer's control and withdraw or replace scope on expiry,
revocation or changes. The runner rechecks the exact scope and authority
before returning an evaluation report and rechecks the validity windows
against current UTC. A digest establishes byte identity and depends on
this trusted review for provenance and permission. For consented modern
email see the [private adapter workflow](private-adapter-v1.md). Training
and public publication have separate authority.

A prediction file has these required fields.

| Field | Meaning |
| --- | --- |
| `schema` | `fdec-benchmark-predictions/v1` |
| `classification_schema_version` | String `1` |
| `corpus_sha256`, `target_sha256`, `config_sha256`, `purpose`, `kind` | Exact scope binding |
| `cases` | One prediction per admitted case, with `case_id` and a canonical v1 `classification` object |

In each prediction, `probabilities` and `elapsed_us` may be absent or null.
A probability object may include `topics`, a full ordered list of 12
independent topic probabilities, and individual `spam`, `phishing` and
`malware` positive-event probabilities. Entries are integer millionths in
[0, 1000000]. Topic order is work, personal, finance, shopping, travel,
social, newsletters, marketing, education, health, legal, other. Hard
labels and raw margins provide no probability evidence. The timing unit
is integer microseconds in [1, 3600000000], for a fixed independently
reviewed per-case inference phase.

The language review may cover a subset of cases. Use the fixed primary
language tags `ar de en es fr hi it ja ko nl pl pt ru tr uk und zh`.
Unmapped, unrecognized during review, and unresolved multilingual cases
use `und`. The CLI rejects unsupported values and joins the reviewed
mapping from the scope. It reads no language free text from predictions.

Scope is limited to 2 MiB, predictions to 16 MiB, and corpus and authority
to 64 MiB apiece. The accepted corpus is limited to 10,000 cases. Duplicate,
missing, foreign and unadmitted IDs, mismatched purposes, unexpected fields
and out-of-range observations reject. The runner opens no sample payloads,
model artifacts or evidence paths.

## Report calculations

- **Topics.** Gold contributes only when classified. Each canonical topic is
  observed one-vs-rest. A gold-positive topic missing from an unknown or
  abstained prediction counts as an FN. Gold-negative topics on that row
  have no predicted positives, and the report gives explicit unknown and
  abstained counts and decision coverage. Micro F1 pools TP, FP and FN.
  Per-topic F1 is 2TP / (2TP + FP + FN) and is null for a zero denominator.
  All-12 macro F1 averages the canonical categories, substituting zero for
  undefined category F1 when there is assessed topic gold. Gold-supported
  macro averages categories with at least one gold positive. With no
  assessed topics both macro scores are null. [F1 reference](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html)
- **Priority and action.** Rows are assessed gold labels, columns are
  canonical predicted labels followed by an unresolved column. Unknown gold
  priority and unassessed gold action increment `gold_unassessed`. An
  unclassified prediction's advisory action is unresolved. A classified
  prediction's `review` is a valid predicted action.
- **Security.** Spam, phishing and malware are assessed independently of
  topical status, as required by the canonical contract. Unknown gold is
  excluded. Decided false-positive rate is flagged predictions over decided
  gold-clear cases. Unknown predictions are counted separately for gold-clear
  and gold-flagged. Full-clear bounds assign the unresolved clear cases all
  clear or all flagged and divide by every gold-clear case. These two limits
  describe unresolved predictions. The separate Wilson interval describes
  binomial uncertainty under its stated assumptions.
- **Calibration.** Per-topic and per-security-head Brier is mean squared
  probability error against assessed binary gold. Ten equal-width reliability
  bins use inclusive lower and exclusive upper bounds, including 1 in the
  last bin. Each bin shows the count, mean predicted probability and observed
  fraction. Expected calibration error is the sample-weighted mean absolute
  difference between the two bin means. Scored counts include cases with
  both typed probabilities and assessed gold for that event. A zero scored
  count produces null Brier and ECE. Partial probability availability can
  change which cases are represented. [Calibration reference](https://scikit-learn.org/stable/modules/calibration.html)
- **Uncertainty.** Two-sided Wilson 95% score intervals use the assessed
  decision-coverage and decided gold-clear false-positive denominators. A
  zero denominator yields a null rate and interval. The interpretation
  assumes independent Bernoulli cases for the given denominator and a
  representative sampling design for any population claim. Correlated mail
  threads, selection and small purposive samples limit that interpretation.
  F1, Brier and aggregate timing are point summaries in v1.
  [Wilson reference](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm)
- **Counts and timing.** Language counts cover the full admitted cohort.
  Fixed timing inputs produce count, min, nearest-rank p50 and p95, mean,
  and max. With no measurements, timing is unavailable. Runtime wall-clock
  measurements of the evaluator are outside the report.
