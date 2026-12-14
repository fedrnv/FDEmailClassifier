---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-094
epic_id: FDEC-EPIC-D011
candidate_sha: 0d4b1daaf298ca7f733cb77b5231bd395da88c50
candidate_tree: 1a32949cda0cc2c76feccd8ac801df3ce0987513
ledger_sha: cf2b2de0bf7f779295cbd9f90fc381de3ccb798a
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 74a17ecb9e2a19c04c38c60d7674a6b7d1fffadb5e1261c6334568da04df94c3
gate_closure_proof_sha256: f7a1b32d4038885f1e57fc014782a4b37a57b12e8a6e36152bdd09083eaa940f
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
reviewer: codex-fdec094-r001-independent
result: Accepted
---

# D011 independent acceptance review R001

**Accepted** for the exact rights-safe software and local technical package scope. The fresh owner-authorized Codex context (gpt-6.2-sol) did not implement the Epic or execute FDEC-093. The shared development host and immutable published inputs support independent model-session review.

## AC-01

Replayed the D011 membership replacements FDEC-074–079 → FDEC-089–094 and additions FDEC-324, FDEC-325 and FDEC-327. The nine effective members consist of seven implementation or preparation tasks, the Done FDEC-093 gate and this review. All seven implementation parents were Done on the frozen candidate and bound by the gate, including the late explicit FDEC-327 edge. FDEC-094 has the sole prerequisite FDEC-093. D011 was Active and its D003 dependency was Done. Reviewed D002 R002's bounded software acceptance and D003's R002 synthetic closure for the scope of the upstream authority.

Rehashed 353 canonical path/SHA-256 references across 154 unique paths in the two gate readiness records, gate result and proof, and canonical independent-review readiness. Each was resolved with `git cat-file blob a77790f425e8e7ab70e9ae2fb8481ad97a4a6e7c:<path>`. The gate result, proof and replay harness matched their published hashes. The claim-to-candidate diff adds only the FDEC-327 edge and renewed gate readiness. The candidate-to-request diff has twelve additions in D011 gate/review events, evidence, request and the first gate version request. `git diff --exit-code 0d4b1da..a77790f -- . ':!Tasks'` exited zero. Across the accepted D011 implementation period `git diff --name-status 1e2f78a..0d4b1da -- . ':!Tasks'` identified the training registry, recipe and fallback, distribution audit and lineage, stock scripts and inactive stage package. The four validator files in that interval came from FDEC-326 and are limited to exact accepted historical event replay. The full diff passed `git diff --check`.

Read the seven implementation verification records bound by FDEC-093 and the relevant frozen source. The registry checks exact source identity and separate commercial training, FDFiles inference and weight distribution decisions. The reviewed seed's narrow training permission leaves other required purposes pending. Other optional sources have unapproved or unresolved decisions. The production plan returns `insufficient_data`. The selection logic checks inventory-source and receipt identities before trainer replay. Eligible primary input takes precedence over a previously reviewed project-authored fallback. Signed consent, train split, receipt replay, independent label review and rechecks apply to both. The audit derives an HMAC lineage over admitted train rows and separately requires source rights, checkpoint/export authentication and independently bound review for inference or distribution. FDEC-090 numerical CPU, FDEC-092 authenticated counterfactual checkpoint and export proofs, and the gate's package CPU loads remain reused evidence for their exact unchanged inputs.

Independently called `corpus_lineage.summarize` in CPython 3.14.5 via `python -B -` with the inventory iteration stubbed at its read-only boundary. Three hand-counted train rows used two groups across two sources, one duplicated content value and four represented source rows. One held-out row and one consent-exclusion marker were present. The output matched the hand-counted metrics, including two distinct contents, one duplicate, and one excluded inventory row, and was invariant to reversing input order. Changing one private normalized value changed only the row HMAC among the two fingerprints. The aggregate JSON contained no fixture body canary.

In WSL, direct `stat -c %s` and `sha256sum --strict -c` checks matched the retained Q5 and Q4 archives and adjacent sidecars. Q5 was 534,023,348 bytes with SHA-256 `9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb`. Q4 was 473,668,104 bytes with SHA-256 `190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df`. Both are below 536,870,912 bytes. The two-build and exact GGUF/native load evidence is bound by FDEC-324, FDEC-327 and FDEC-093. Those CPU probes exercise technical loading with an invented prompt. The packages preserve pinned upstream license and model-card bytes, provenance and quantization notices. Exact model admission, product security and workflow qualification, and redistribution approval remain separate.

In the frozen checkout the active workflow directory was absent. `powershell -NoProfile -File docs/release/fdupdate/Test-StageRelease.ps1 -CanonicalPublisher <temporary fdupdate-publish.py>` passed against the pinned FDUpdate local Git blob `08eb43300c7052902f57b722586ba7e564009e9f:docs/examples/github-actions/fdupdate-publish.py` (SHA-256 `b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08`). The stage accepts exact authorized synthetic SDK/model inputs and independently checks the committed manifest and workflow, model admission and rights evidence and artifact identity. No FDUpdate workflow, uploader, endpoint or credentials were used.

## AC-02

Repeated the exact FDEC-093 harness (SHA-256 `7d2e9e0bf2d2e30cd93c21c6b9b507219865575a5fe48a46e90246d82bf833d1`) as `tests/d011_targeted_gate.py` from the exact detached candidate. Commands used the pinned Windows CPython 3.14.5 FDEC-324 environment with PyArrow 26.0.1 and `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

```powershell
$python = 'C:/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter/venv/Scripts/python.exe'
& $python -B tests/d011_targeted_gate.py
& $python -B -m unittest discover -s training/datasets -p test_source_registry.py -v
powershell -NoProfile -File training/datasets/test-allowlist.ps1
```

The two cross-entry tests passed in 436.898 seconds and the six registry tests passed in 5.304 seconds. The scoped PowerShell allowlist positive and negatives passed. All three invocations exited zero. The fresh D002 synthetic Parquet, JSONL and EML fixture with split seed 19 exercised signed-input primary, reviewed fallback and private audit through the real CLI entry points. Unknown, missing-decision, denied, changed-identity and altered sensitive-receipt cases failed closed. The fixture scanned stdout and stderr for source text, prompt, key, IDs, per-message hashes and private paths, and compared the filesystem path set before and after each CLI. The checked-in standalone entry points reported `insufficient_data` without using an unknown private request token. The existing catalog remains clear of newly admitted production inputs. Both real-email accuracy and classifier metrics over real cohorts are unverified.

Independently repeated the frozen `scripts/package/stock-model.sh --unpack` negative scenarios with an all-zero wrong expected digest on the exact retained Q5 archive and with a 536,870,913-byte sparse input using the valid archive digest. Both exited nonzero with static integrity or size failures and produced no destination. The disposable WSL scratch directory and staged publisher cleaned up. The review's temporary harness was removed and the detached checkout returned to its clean publication revision.

## Record reconciliation and cleanup

The first published claim committed canonical LF bytes while its readiness hash captured the CRLF worktree variant. The immutable reconciliation event and v2 evidence bind exact canonical bytes and the owned claim before technical checks. The review result uses v2. Manual FDTasks 5.13 and exact governing rule bytes are bound there. The header's native FDTasks 5.6 digest is the replay pin.

The prior gate's four preliminary software-only directories remain under `C:/Users/Administrator/AppData/Local/Temp/2`. Read-only enumeration confirmed `fdec-d002-pipeline-wc1uuiyn` and `fdec-d002-pipeline-lk0j4lxg` each contain 61 files and 94,517 bytes. `fdec-export-contract-oym1zj6b` and `fdec-export-contract-8e99wdv2` each contain 15 files and 3,347 bytes. No descendant was a reparse point. FDEC-093 records two automated cleanup actions rejected as `blocked by policy`; the independent review did not retry them. The residues are preliminary synthetic fixtures outside the frozen source, separate from the final gate and this review. Administrator cleanup still requires an approved route.
