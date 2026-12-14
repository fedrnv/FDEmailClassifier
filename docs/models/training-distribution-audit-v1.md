# Private training lineage and distribution audit

The D011 audit reads the exact inventory, active signed consent, signed split,
independent label and prompt review, and source runs used for local training.
It checks each inventory and receipt identity against the reviewed D011 source
registry before replaying emails. Run [open-data preparation](../../training/datasets/README.md)
to choose the inputs and identify optional exclusions. The audit evaluates the
actual inputs, including current changes to rights after that preparation.

```powershell
python -B training/export/export_cli.py audit --opt-in
```

With no local inputs the audit reports `insufficient_data`, lists known optional
source exclusions, and produces a model card with both eligibility decisions
blocked. For lineage, supply the whole private input set. Repeat `--source-run`
for every run bound by the inventory.

```powershell
python -B training/export/export_cli.py audit --opt-in `
  --inventory <inventory> --consent <consent> --split-dir <split> `
  --annotations <annotations> --prompt <prompt> --source-run <source-run>
```

Use the same local `FDEC_CONSENT_KEY` as the existing split/trainer
contract. Add `--checkpoint <checkpoint> --model-dir <pinned-local-base>` to
authenticate a PyTorch PEFT or native MLX checkpoint. The audit checks its
training context and exact bytes without decoding state or loading a model.
Add `--candidate-dir <private-export>` to evaluate a PEFT checkpoint's exported
weights. A native MLX checkpoint needs a separately supported and verified
export route before its weights can be assessed for public distribution.

The command emits canonical JSON to standard output. Keep the report private
and choose a new local destination if saving it. The model card is the
`model_card` object within that report. A rejected or mutated training input
exits 2 with a fixed diagnostic and no report.

## What the report binds

The row fingerprint covers the complete train-only normalized subject/body and
reviewed targets in canonical record order. The deduplication fingerprint
covers the exact train-component membership of the signed split. Both are
domain-separated HMAC-SHA-256 aggregates under the local authority key.
Reproduction requires the same key and inputs. Component size counts and exact duplicate counts describe the signed split.
The aggregate represented-source-row count includes rows merged during
normalization. Split lineage retains the existing grouping policy.
The report omits individual row IDs, content hashes, component membership,
local paths, grants, labels and text. Source entries report reviewed dataset
identity, aggregate train and inventory counts, license, and evidence digests.
Sources present only in held-out partitions do not enter the train corpus or
grant rights for it.

## Evidence required for each decision

- **Commercial inference** requires a current FDFiles SaaS inference approval
  for every source used for training and an accepted independent legal review
  of the exact checkpoint metadata and base-model digests. The review must
  address the applicable model, tokenizer, annotation, prompt and provider terms.
- **Public weight distribution** requires current public weight approval for
  every used training source, an exact checkpoint-to-export binding, the
  existing [release gate](export-v1.md#separate-public-weight-rights-gate), and an
  accepted independent quality review of that exact export. Eligibility means
  the candidate can enter separate operator review. It grants no publication
  authorization.
- **Quality** starts unverified. A quality review lists the actual evaluated
  cohorts. Synthetic-only evidence leaves real-email quality unverified.
  The audit reports reviewed coverage and makes no accuracy or language
  coverage claims.

The repository-owned `distribution-audit-policy-v1.json` contains separate
`commercial_inference` and `quality` review lists. Both are empty in the
production policy. An authorized policy change can add entries with `subject`
and `review`. The latter binds an exact SHA-256 to a reviewed JSON file under
`models/audits/`. The commercial subject contains
`checkpoint_metadata_sha256` and `base_model_sha256`. The quality subject
contains `checkpoint_metadata_sha256` and `candidate_manifest_sha256`.
A review uses schema `fdec-distribution-audit-review/v1`, the matching `kind`
and `subject`, `status: accepted`, an independent `reviewer`, UTC
`reviewed_at`, and SHA-256-bound Markdown `evidence` under `models/audits/`.
A quality review adds a nonempty `cohorts` list drawn from `synthetic` and
`real_email`. Private export contents never select or supply either review.
The existing `release-gate` command still checks its legacy redistribution
contract. Use `audit` for the additional D011 rights, provenance and quality
decisions.
