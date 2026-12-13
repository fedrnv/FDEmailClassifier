---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-021
epic_id: FDEC-EPIC-D003
candidate_sha: ce0940e4b8cbe06cf34eeb84570df754cc6d4ff1
candidate_tree: 8c892dc0e9eecbdd587b24c8648b7c19d0966289
ledger_sha: 1c4687c1a9a85a8bcb6b6808b3598c3e2117322a
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
gate_result_sha256: 257f688306c4ff290c7ce3bb6c4ffcd718eb19f56445a30355d2484a40823b9e
gate_closure_proof_sha256: 9f084b0b51e5bd6a2cc3c7d67e4d9c51353893347f70bc1a849b28de6140e964
reviewer: Codex FDEC-021 independent gpt-6.2-sol session
result: Accepted
---

# D003 independent acceptance R001

**Accepted** for the owner's D003 development scope using synthetic
verification at the exact passing source. AC-01 and AC-02 passed. The review
found no blocking issue within the accepted development scope.

The reviewer started in a fresh Codex context with the published evidence
handoff and had no role in FDEC-087 or FDEC-020 development, implementation,
testing, or gate verdicts. The developer host, repository object store,
and some verification dependencies were shared. This is independence from
implementation, with shared evidence custody.

## AC-01

Verified the tested commit, tree, developer policy, gate PASS and Done,
and 291 distinct canonical SHA-256 bindings in the gate closure proof and
readiness. The tested commit to gate-closure ledger delta consists of six
additions confined to FDEC-020 events, evidence and its first version request.
The gate scope amendment and its bound verification establish the owner's
synthetic development boundary. The decision applies to the source under
test; later claim and review records are provenance.

Inspected the direct prompt-to-metrics and calibrated abstention contract,
the versioned calibration consumer and its Python/Rust boundary vectors,
checkpoint and guarded split evidence, protected MLX numeric return, PEFT
orientation and integrity checks, export candidate verification and rights
gate. Strict output parsing keeps invented prompt content out of metrics;
an unresolved phishing decision remains unresolved. The compact path
requires private POSIX storage and refuses before writing on Windows.
FDEC-087's prior numerical execution and exact readback evidence retain their
original host, artifact and authority scope.

The retained gate logs record the initial dependency failures and corrected
tooling runs. An additional compact suite in the recovery log skipped both
POSIX-only cases on Windows. The final gate scope uses historical FDEC-251
positive POSIX evidence and the current Windows refusal. The review verified
the final driver mapping and failure propagation, independently ran the
direct interaction, pinned schema and budget groups, and used the gate's
published execution results for the remaining groups. There was no second
whole gate run. Historical FDEC-015 and FDEC-016 observations, FDEC-017/018
fixture arithmetic, FDEC-019 random-tensor export, FDEC-262/263 stock parity
and loader observations and FDEC-314/315/316 protected resource observations
retain their original input and environment scopes. They do not establish
a production memory budget or real-mail reliability.

The candidate preserves the repository Apache-2.0 project license and third-party
notice boundary. The checked release policy contains an empty trained-weight
audit list. The export path requires exact artifact evidence, a separate
documented rights decision, current signed authority and subsequent operator
authorization; fixture provenance confers none of these. The open FDTasks
redistribution issue remains a distribution boundary recorded in the
third-party inventory. No outside legal or weight-publication clearance is
granted by this review.

## AC-02 and local reproduction

On Windows AMD64 at the detached frozen source, existing CPython 3.13.17,
NumPy 2.4.4 and safetensors 0.7.0 ran these commands with bytecode output
disabled. The fixture environment path is relative to the local Temp directory.

```powershell
$python = Join-Path $env:TEMP 'FDEC-020-CPython313/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:CUDA_VISIBLE_DEVICES = ''
$env:PYTHONNOUSERSITE = '1'
& $python -B -m unittest discover -s tests/d003 -p test_contract.py -v
& $python -B -m unittest discover -s Tasks/items/ai/FDEC-314-q5-three-gib-cpu-budget/scripts -p 'test_budget_*.py' -v
```

All three direct interaction tests exited 0 in 0.991 seconds. The numerical
negative fixture provoked explicit export-rights refusal before the simulated
current-authority callback, preserved the existing manifest, rejected altered
adapter bytes, and left the originating numerical checkpoint byte-identical.
The Windows refusal left no output directory. The 15 budget tests exited 0
in 0.349 seconds, including changed identity, missing gate and preserved
interrupted/failed state.

`py -3.13 -B -` with `check-review-v1.py` as stdin from the frozen source
verified the 291 evidence bindings and the exact six-addition delta. It also
captured all ten final runner invocations and produced exit status 1 from
the runner after injecting an export-group failure. This was a process
orchestration check with simulated group outcomes.

`py -3.13 -B training/export/verify-schema-inputs.py` initially exited 1
with `FileNotFoundError` on a clean checkout lacking the ignored schema cache.
The exact three public schemas listed in the pinned FDEC-019 observations
were restored after verifying download size and SHA-256. The same checker
exited 0, and the added copies and cache directory were deleted. No model
or mail files were opened or obtained.

The direct tests disposed of their temporary fixtures, and the frozen
checkout remained Git-clean. The gate's two named local transcripts remain
available under Temp. Earlier cleanup of the gate-owned
`FDEC-020-CPython313` environment was rejected by the development shell's
recursive-deletion policy. That environment was used read-only for this
review and remains in Temp along with the gate's retained logs.

Actual trained-model admission and use, real email and training data,
actual model-quality claims, CUDA, and publication each retain their own
authority and evidence requirements. FDEC-021 records the independent
development verdict. Epic closure and version allocation have separate
publication records.
