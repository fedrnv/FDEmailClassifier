# Audited dataset admission

Run `powershell -NoProfile -File training/datasets/assert-allowlist.ps1` to validate
the complete registry and its bound audit/report/observations. This succeeds when
blocked sources are correctly excluded; it does not download or approve all data.

Before any opt-in ingestion, request one exact descriptor:

```powershell
powershell -NoProfile -File training/datasets/assert-allowlist.ps1 -Action include `
  -DatasetId weijianzhg/email-triage-action-seed `
  -Revision 8c98baa8b10a1dddd676c860d9e1b86c89141c38 `
  -ArtifactPath data/train.parquet -Purpose commercial_training `
  -Target specialized-email-classifier
```

Inside PowerShell, invoking the script with `&` returns a descriptor object.
Only success permits the later loader to consider that pinned artifact. Verify
its SHA256/size before parsing, preserve source/license/audit attribution and apply
privacy/content checks. No Hub script may be executed. Data belongs outside Git,
under the existing ignored `training/data/` convention or a private external cache.

Unknown sources, changed revisions/files, other targets and redistribution reject.
`imnim` and `talby` remain blocked. General chatbot/generative training or weight
publication is outside this audit. A target argument declares intended use; it
does not inspect a training implementation. Changes to rights require a new
reviewed audit and updated binding, not an unchecked inclusion switch.

See [the source-specific audit](../../docs/legal/datasets/audit-2026-11-20.md).
Run `test-allowlist.ps1` for metadata-only positive/negative acceptance fixtures.

FDEC-009's [opt-in ingestion](INGESTION.md) consumes this guard before transfer or
parsing, verifies artifact bytes, normalizes MIME/body text and preserves duplicate
annotations in ignored private runs. It does not broaden any rights decision.

## D011 three-purpose source planning

Run the versioned registry through the metadata-only D011 admission command:

```powershell
python -B training/datasets/source_registry.py
```

By default the command evaluates every catalog entry. Repeat
`--source ID REVISION ARTIFACT SHA256` to choose exact primary candidates. The
registry can also supply independently cleared project-authored fallback entries
when no primary candidate qualifies. It emits JSON with admitted descriptors and per-source exclusions.
Unknown request identities are identified only by their zero-based request
position. An unreviewed, denied or pending purpose excludes that source while
other eligible sources remain available. A valid plan with an empty admitted
list reports `insufficient_data`. A malformed catalog or changed audit evidence
fails with exit 2 and no plan.

The [registry and audit notes](../../docs/legal/datasets/audited-source-registry-v1.md)
describe the three independent purpose decisions and their limits. An admitted
descriptor is only a source-planning result. Before any use, check exact bytes,
applicable notices and any approved restrictions, then apply the relevant
lineage, privacy, consent, model and release gates.

Run the metadata-only acceptance tests with:

```powershell
python -B -m unittest discover -s training/datasets -p test_source_registry.py
```
## D011 approved open-data recipe

Run the metadata-only plan from the checkout.

```powershell
python -B training/datasets/open_data_recipe.py plan
```

The versioned manifest lists only exact artifacts admitted by the reviewed
registry for commercial training, paid FDFiles inference, and distribution of
the resulting weights. Its canonical SHA-256 also binds the
fixed MLX and PyTorch trainer configurations. The current catalog reports
`insufficient_data`. The imnim dataset has unresolved row provenance. The
weijianzhg triage seed retains its narrow specialist training and evaluation
approval through the [existing intake](INGESTION.md). D011 requires separate
rights decisions for paid SaaS inference and resulting weights. SpamAssassin's
reviewed record gives the sender-rights and privacy reasons for exclusion.
The plan also reports the missing exact approvals for unresolved Enron and
unaudited external LLM output.

The `plan` and `prepare` commands both accept repeatable
`--source ID REVISION ARTIFACT SHA256` to consider optional primary sources.
Preparation uses source identities present in the supplied inventory to determine
availability. It considers the reviewed project fallback only when no eligible
primary source is available.

A fallback entry must have all the normal purpose rights and an independent
`project_authored_fallback` path and SHA-256 binding in the audited registry.
The bound JSON review has schema `fdec-project-fallback-review/v1`, the exact
`identity` object (`dataset_id`, `revision`, `artifact`, `sha256`), and
`authorship` set to `independently-reviewed-project-human-authored`. The current
catalog has no such clearance. Existing Codex-authored software examples remain
fixture-only.

Once an exact artifact passes the D011 plan and the existing audited intake,
prepare the private train partition using local receipts and independently
reviewed annotations, prompt, and signed consent.

```powershell
$inputs = @(
  '--inventory', 'training/data/approved/inventory.json',
  '--consent', 'training/data/approved/consent.json',
  '--split-dir', 'training/outputs/approved-split',
  '--annotations', 'training/data/approved/training-gold.json',
  '--prompt', 'training/data/approved/independent-training-prompt.json',
  '--source-run', 'training/data/approved/source-1'
)
python -B training/datasets/open_data_recipe.py prepare --opt-in --engine mlx @inputs
```

Repeat `--source-run` for each intake in the selected private bundle. Supply an
inventory, receipts, split, and signed review for that same bundle. Optional
candidate exclusions do not invalidate a bundle containing only selected sources.
An approved bundle must be signed over its complete inventory, so a bundle mixing
selected and excluded sources is rejected before payload replay. Preparation
checks every declared inventory source and receipt against the approved manifest
before invoking the existing trainer input builder. The builder replays pinned local bytes, checks
current consent and review signatures, and builds only the train partition in
memory. A successful preparation prints source identities, exact private input
fingerprints and a train-row count. Keep this output private. An empty plan
returns `insufficient_data` before opening any supplied inputs or credentials.
If eligible catalog entries are absent from the inventory, preparation returns
`insufficient_data` before reading receipts or opening a source payload.

With a current `prepared` result and separate operator authorization for actual
training, follow the [Mac MLX handoff](../../docs/training/MACBOOK_M4_HANDOFF.md).
Use `training/config/mlx-trainer-v1.json` and the same private inputs in the
existing trainer. An authorized host with a supported CUDA runtime can instead
prepare with `--engine pytorch` and use
`training/config/peft-trainer-v1.json`, as documented in the
[trainer runbook](../finetune/README.md). Both profiles pin seed 17. Repeat
preparation after any change to the catalog, config, or private input. The
trainer applies its own independent admission checks at execution and resume.
Quality claims and release require their separate gates.

```powershell
python -B training/finetune/train.py train --opt-in --engine mlx @inputs `
  --config training/config/mlx-trainer-v1.json `
  --handoff-dir 'training/data/approved/mlx-handoff' `
  --model-dir 'models/downloads/qwen-stock-v1' `
  --output-dir 'training/outputs/approved-open-data-run'
```

The focused checks use existing counterfactual software policy and signed
intake fixtures. The numerical CPU check exercises the actual LoRA update and
resume path using seeded random token IDs.

```powershell
python -B -m unittest discover -s training/finetune/tests -p test_open_data_recipe.py
python -B training/finetune/train.py cpu-check --opt-in
```

Use the prepared runtime and dependencies described in the trainer runbook
and intake guide. The fixture and numerical outcomes cover software behavior.
