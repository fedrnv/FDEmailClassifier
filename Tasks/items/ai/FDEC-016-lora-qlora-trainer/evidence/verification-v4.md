# FDEC-016 version 1.0 CPU acceptance

Source: `a90c2962f4da816ae8807fc8e8b530f337c2b0fe`. Source-state SHA-256: `b8d2f6a0e89f3afe67f04f61eb9042e87a52eaa1b0410f8736ab8fb75a07e8c7`. Developer policy 5.7 SHA-256: `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. The existing admission validator retains its qualified 5.6 policy identity.

| Criterion | Local evidence | Result |
| --- | --- | --- |
| AC-01 | `.venv/export/Scripts/python.exe training/finetune/train.py cpu-check --opt-in` | PASS. Four numerical LoRA updates, frozen base, adapter change, exact optimizer and RNG checkpoint replay. Synthetic token IDs; no emails or pretrained weights. |
| AC-02 | `.venv/export/Scripts/python.exe -m unittest discover -s training/finetune/tests -p test_finetune.py -k checkpoint -k hash_rebinding -v` and the CPU check | PASS. Three tests cover private checkpoint resume, altered data/signature rejection, authority change and write rollback. CPU check also verifies overwrite preservation and tamper rejection before decoding. |

Windows x64, CPython 3.14.5, torch 2.15.0, transformers 5.23.0, peft 0.22.0, safetensors 0.8.0 and numpy 2.5.5. The local runtime uses the exact previously audited Windows wheel hashes. The first offline install stopped because the separately audited sentencepiece wheel was missing; after restoring its exact audited hash the offline install succeeded. No CUDA execution was performed. GPU behavior is unverified and is outside this version's acceptance. No model or dataset distribution rights are implied.

Detailed command output is `test-output-v4.txt` and `cpu-check-v4.json`, with their identities in `result-v4.json`. The fixture uses owned temporary directories and reports checkpoint preservation. Existing private handoff artifacts and unrelated IDE files were preserved. FDEC-087, the D003 integration gate and independent review, FDFiles integration, and release remain open.
