# Language coverage v1

The [versioned roster](../../../training/eval/languages/roster-v1.json) contains
119 evaluation buckets. Current classification evidence supports **0 verified,
0 experimental, and 119 unsupported** buckets. There is no accepted independent
per-language quality decision or approved per-language threshold in this version.

The roster tracks the April 2025 Qwen3 launch scope. It includes languages,
dialects and script-specific buckets. Chinese expands to `zh-Hans`,
`zh-Hant` and `yue`. Arabic expands to the eight named varieties, including
`arb` for standard Arabic. Those are distinct benchmark buckets. The Qwen3
family's pretraining scope provides a starting point for evaluation. Each
classifier claim requires its own measurements. Tags use the
[IANA Language Subtag Registry](https://www.iana.org/assignments/language-subtag-registry/language-subtag-registry)
and match reviewed gold tags exactly, including script and case. A general
`zh`, `ar`, or regional variant has no implicit match.
[Qwen3 launch roster](https://qwenlm.github.io/blog/qwen3/#key-features) ·
[Qwen3 technical report](https://arxiv.org/html/2505.09388#S3.SS1)

| Status | Evidence required |
| --- | --- |
| `unsupported` | No admitted measurement for the exact tag. This also covers tags exercised only by fixture arithmetic. |
| `experimental` | An independently identified evaluator artifact contains results for the tag. A qualifying per-language quality decision is pending. |
| `verified` | The exact measured artifact and language tag have a repository-accepted independent quality decision under an approved policy. The decision must identify the exact model and evidence and record its applicable scope, criteria and outcome. |

Verification is scoped to the exact decision. For example, a topical
measurement leaves security accuracy, calibration, other scripts and other model
artifacts unestablished. Software fixtures carry fabricated classification
metadata for arithmetic checks only and leave every model-quality status
unsupported.

## Generate a local report

From the repository root with Python 3.13, use new destinations inside the
existing ignored private output area:

```powershell
python -B training/eval/languages/report.py --output-dir training/outputs/language-coverage-001
python -B training/eval/languages/report.py --software-fixture --output-dir training/outputs/language-coverage-fixture-001
python -B -m unittest discover -s training/eval/languages -v
```

The versioned JSON report contains a row for every roster tag in stable order.
The roster SHA-256 binds names and groups to those tags. Missing metrics are
`null`. For populated buckets it reports evaluator-provided row count,
topic-eligible and topic-decided counts, and topic micro F1 using the existing
[metric definitions](../evaluation-v1.md). Read F1 alongside assessed counts
and decision coverage. Full per-head evaluation detail stays in the evaluator
artifact. Repeating the same inputs produces the same report bytes. The
existing evaluator publisher writes `metrics.json` and commits the result
with `receipt.json` in a new directory. Invalid inputs and occupied destinations
produce an error and preserve previous reports.

## Use admitted measured output

For a locally admitted and completed stock-model run from
[`evaluate.py`](../../../training/eval/evaluate.py), keep the evaluator output
and coverage report in operator-controlled private storage. Before invocation,
an independent authorized reviewer must resolve the exact artifact, review its
inference and data provenance, rights and current consent, confirm the applicable
scope and provide the authorized `metrics.json` SHA-256 through a separate
trusted channel. Preserve the evaluator's original receipt. A digest computed
by the submitting process or copied from the candidate's receipt alone provides
no independent authority.

```powershell
python -B training/eval/languages/report.py --evaluation-dir <protected-evaluation-dir> `
  --trusted-evaluation-sha256 <independently-approved-evaluation-digest> `
  --output-dir <new-protected-report-dir>
```

The harness checks the exact pinned bytes, receipt, current evaluator source
and prompt, frozen stock model profile and supported aggregate shape. An
unrecognized language tag rejects the input. The evaluator's existing admission
and recheck process governs actual inference. The coverage harness reads
aggregates only. Run it offline, keep approved inputs stable throughout use, and
withdraw the trusted pin if its underlying approvals or evidence change.

This is a local reporting format. The existing [public benchmark review
contract](../../benchmark/publication-v1.md) permits no per-language measured
breakdown under its current public schema. Redistribution of datasets, model
weights or private measurements requires the applicable separate approval.
