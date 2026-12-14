# FDEC-090 approved open-data recipe verification

Published claim `afa9a2ce338e4ab356961449c19032103da8aefd`.
Tested source index tree `00f8d2b764fbb2bf36e3337795ba9184523bd8cf`.
Developer policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The claim binds the accepted task, owner Mac execution event, rules, D003 and
D011 streams, and the published FDEC-089 registry decision.

## Exact local checks

Run in the isolated elevated Windows checkout with PowerShell 5.1. The
metadata-only plan used CPython 3.13.17. The Python fixture and numerical suite
used the existing locally pinned CPython 3.14.5 and pyarrow 26.0.1 environment.
The numerical check loaded torch 2.15.0, transformers 5.23.0, peft 0.22.0,
safetensors 0.8.0 and numpy 2.5.5.

```powershell
python -B training/datasets/open_data_recipe.py plan
$python = 'C:\GitHub\FDEmailClassifier\training\outputs\fdec324-stock-converter\venv\Scripts\python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $python -B -m unittest discover -s training/finetune/tests -p test_open_data_recipe.py -v
& $python -B -m unittest discover -s training/finetune/tests -p test_finetune.py -v
& $python -B training/finetune/train.py cpu-check --opt-in
powershell -NoProfile -File training/datasets/test-allowlist.ps1
git diff --cached --check
```

## AC-01

- PASS. The production plan excluded five sources, with zero approved artifacts
  and `insufficient_data`. Manifest SHA-256
  `9b67ac2c98715c7dfdc74f94a624c0edb6a826c89b8371fb0dc0a23a39b9aef1`.
  Even an explicit `prepare --opt-in` reported insufficient data without
  opening the supplied nonexistent paths. The imnim dataset lacks established
  row provenance. The weijianzhg seed's specialist training approval has no
  paid FDFiles inference or trained-weight distribution decision.
- PASS. All eight focused tests passed in 571.487 seconds. The suite used the existing D002 counterfactual three-source
  fixture, with generated Parquet, JSONL and EML software tokens in an isolated
  temporary checkout. It ran the actual source-identity, intake replay,
  train-only split, signed consent and independent-review protocol. The
  grouped split used seed 19. Repeated preparation produced identical metadata
  and exact source/inventory/review bindings without writing files or
  exposing fixture text or the prompt.
- PASS. The numerical harness initialized a tiny random Qwen3 and real PEFT
  LoRA on CPU. Model/optimizer seed 17 and numerical input seed 104729 yielded
  four updates. Adapter parameters changed, frozen parameters stayed exact,
  and a two-plus-two checkpoint/resume matched the uninterrupted optimizer,
  adapter and RNG state. Existing checkpoints were preserved and tampered
  state was refused before numerical decoding. This is a technical fixture
  and used neither loaded stock tensors nor fixture text.

## AC-02

- PASS. An otherwise legacy-eligible source with a denied or missing paid
  inference decision, or absent from the D011 registry, was excluded before
  any trainer input replay. The remaining admitted metadata stayed available.
  A receipt injected with private fixture sentinel data was rejected before
  replay, with an empty stdout and a fixed diagnostic that omitted the
  sentinel. The fixture remained isolated.
- PASS. All 20 existing trainer software tests passed in 910.190 seconds.
  The scoped specialist allowlist passed. The staged diff passed Git's whitespace check. Existing trainer
  and checkpoint code stayed byte-identical.
- No corpus download, actual training, real email, external data transfer,
  model publication, or hardware handoff occurred. GPU/MLX training and
  product quality were outside this evidence. Temporary tests owned and
  cleaned their fixture directories. Gate and independent review remain
  separate D011 tasks.
