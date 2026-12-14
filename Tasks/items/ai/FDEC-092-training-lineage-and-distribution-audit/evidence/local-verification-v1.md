# FDEC-092 training distribution audit verification

Published claim `26b8433458163fcac97f3f3def7eb1665dedb795`. Tested source index tree
`97f9fd3dcdeb84720b5f3c4ff062a91b75ba27c4`. Developer policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.

## Local commands

Elevated Windows and CPython 3.14.5. The existing pinned export tooling and
pyarrow 26.0.1 were reused from the local FDEC-324 converter environment.

```powershell
$AuditPython = 'C:/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter/venv/Scripts/python.exe'
& $AuditPython -B -m unittest discover -s training/export/tests -v
& $AuditPython -B training/export/export_cli.py audit --opt-in
git diff --cached --check
& scripts/validate_tasks/repository.ps1
```

## Acceptance

All ten focused tests passed in 1,537.777 seconds on the final source tree.

- AC-01 passed on an isolated three-source software fixture with real signed
  consent, split, label review, replay and checkpoint integrity checks. The
  report rederived train-only fingerprints and aggregate deduplication
  lineage, with bound per-source rights evidence.
- The counterfactual signed export had to bind the exact raw checkpoint
  metadata digest and pass the existing redistribution gate. The audit
  required a separate exact-candidate quality review. A synthetic-only
  review preserved the unverified real-email status. Commercial inference
  and public weight distribution were independently denied and admitted
  under distinct fixture decisions.
- AC-02 passed. Unregistered, missing, denied and changed source identities
  were rejected before payload replay. Changed training labels, model review
  evidence and checkpoint bytes failed closed. Report and diagnostics checks
  found neither fixture email contents nor input paths, record IDs or
  per-email hashes. With no private inputs, the production CLI reported
  `insufficient_data`, with both eligibility decisions blocked.
- The six legacy export tests passed, including signed candidate integrity
  and the existing redistribution gate. The trainer implementation SHA-256
  remained `2966a9839d3885df0efe22087c8c3cf69e57b8c656d76cb656288ab440e68fe0`.

The default interpreter lacked pyarrow. The pinned local interpreter ran the
fixtures. The fixture models, review grants, and numerical weights were
counterfactual software inputs. No production model quality, commercial
eligibility, public redistribution, or actual training was demonstrated.
Native MLX checkpoint eligibility was not exercised on Apple hardware.
Temporary fixtures used owned test cleanup. The disposable checkout will
be removed after the exact closure is read back from main.
