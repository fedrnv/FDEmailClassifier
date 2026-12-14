# FDEC-091 rights-aware source selection verification

Published claim `baf8da113c257d5bbca4282504fa6ed35797fdce`.
Tested source index tree `b782500fb848e105351e484d064e695921f40da9`.
Developer policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.

## Local commands

Elevated Windows, PowerShell 5.1 and CPython 3.13.17 for the repository metadata
and registry checks. The signed-fixture tests reused the existing CPython 3.14.5
environment with pyarrow 26.0.1.

```powershell
python -B training/datasets/open_data_recipe.py plan
python -B -m unittest discover -s training/datasets -p test_source_registry.py
$recipePython = 'C:/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter/venv/Scripts/python.exe'
& $recipePython -B -m unittest discover -s training/finetune/tests -p test_open_data_recipe.py -v
powershell -NoProfile -File training/datasets/test-allowlist.ps1
git diff --cached --check
```

## Acceptance

- AC-01 passed. The unqualified production catalog selected zero artifacts and
  returned `insufficient_data`. Its default manifest SHA-256 remains
  `9b67ac2c98715c7dfdc74f94a624c0edb6a826c89b8371fb0dc0a23a39b9aef1`.
  SpamAssassin retained the reviewed sender-rights exclusion, and the plan
  reported the unresolved Enron and external LLM output approval requirements.
- AC-01 passed. All 12 recipe tests passed in 840.878 seconds. The
  fallback case used the existing D002 counterfactual three-source fixture
  and signed split with seed 19. The prepare CLI selected the exact
  project-authorship reviews bound in the fixture catalog when a primary
  lacked commercial rights and another was absent from the signed inventory.
  The selected examples passed real signed consent, label review, receipt
  replay, and train-only preparation. Eligible primary selection suppressed
  the fallback. No independent review or rights grant for a production
  corpus is claimed.
- AC-02 passed. All-denied input skipped inventory and payload access.
  Registry rights exclusions and inventory mismatches were checked before
  replay. Private receipt and unknown-request sentinels did not enter the
  emitted output. A fallback review for a different digest failed closed.
  All six direct registry tests and the legacy specialist allowlist passed.
- The trainer implementation hash remained
  `2966a9839d3885df0efe22087c8c3cf69e57b8c656d76cb656288ab440e68fe0`.
  The comparison rebuilt the hash over the published bytes and compared it
  with `train.implementation_hash()` in the candidate checkout.

The default Python lacked pyarrow, so its initial fixture setup failed. The
existing audited local environment resolved that infrastructure mismatch.
The fixture inputs and metadata were confined to temporary owned directories
with test cleanup. No corpus download, real email, external data transfer,
model training, or model publication occurred. The D011 gate and independent
review remain separate.
