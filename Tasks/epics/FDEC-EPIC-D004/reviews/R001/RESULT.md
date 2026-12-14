---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-028
epic_id: FDEC-EPIC-D004
candidate_sha: 1e7ec2140814a468e138b05df25c4f227fc83fe8
candidate_tree: 76276f52445a0c518b2a615ae951ddd885544706
ledger_sha: c2adb63506d9067a9ee9a5556631b38f0e9031ce
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 02c53e03a5a4d5d31d9eea364c5fcdca98a6d8fafe8953d443ae40703a3b8ef1
gate_closure_proof_sha256: c932b9eaa05d6cbd3a2320d4d87e3998fc57da56b87845878a6434cfa46563fb
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
reviewer: codex-fdec028-r001-independent
result: Accepted
---

# D004 independent acceptance review R001

**Accepted** for the owner's synthetic Linux CPU software scope. AC-01 and
AC-02 passed for the exact candidate and tree above. The reviewer worked in a
fresh, owner-authorized Codex context (gpt-6.2-sol), independent of implementation
and gate execution, using the shared host and published handoff.

## AC-01

Verified the owner decision (canonical SHA-256
51e565915ccdf1515534bc5b78c9e3cdfa0b31c2de0344f84f6ef1311351cefb),
D003 closure and D004's eight effective members. FDEC-027 depends on all six
implementation and correction members, and FDEC-028 depends on FDEC-027.
The frozen candidate-to-request delta contains only additions to the D004
gate and review completion ledger.

Checked 315 path/SHA-256 bindings across the published gate result, gate proof,
gate closure readiness and review claim readiness. Rehashed all seven retained
receipts and matched the eleven ordered test invocations and passing summaries
to the formal gate result. The run logged 66 passes, the 11/11 footer and an
aggregate Python process exit of zero returned through WSL. All 276 files
in the receipt archive matched a new Git archive of the frozen commit byte
for byte. The runner was extracted as the 276th file, with archive CRLF
normalized to LF for its canonical source identity. The other 275 files
matched the reused native source extraction. The gate selected five ignored
technical cases explicitly and did not exercise the other feature- or
artifact-dependent cases.

Reviewed the bounded MIME and field normalization, prompt and advisory v1
result paths, model loading and activation, and worker boundary against the
member evidence and frozen source. The email layer bounds raw bytes, parts,
nesting and normalized fields, declines attachment and nested-message content,
and exposes static errors without email contents. Its prepared email type has
no Debug or serialization implementation. The classifier escapes untrusted
chat control text or checks it at the evaluated token boundary, validates
complete v1 output, and abstains when it cannot produce a valid answer. Output
is advisory. Real prompt injection resistance, multilingual accuracy and
phishing reliability require measurements on authorized inputs.

Registry activation validates local immutable candidates before swapping at
the expected revision. Snapshot leases enforce the aggregate byte budget.
The worker owns its session and bounds submissions, deadlines, cancellation
and queued results. The native CPU path is opt-in and uses the pinned
llama.cpp source locally. The earlier signed-fixture and Windows checks
retain the scope stated in their member evidence. This review adds Linux CPU
software evidence and leaves the versioned schema and C ABI intact.

Reviewed the Apache-2.0 project license and third-party notice boundary.
The local native dependency uses the pinned llama.cpp revision
29b52d398b294509746ec0a3f28948a3107c0213 and MIT license receipt
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d.
Cargo ran locked and offline. Synthetic generation required no actual
weights or private data. The full supply-chain and distribution review and
unresolved FDTasks redistribution rights remain separate.

## AC-02

Independently ran the following exact selector in Ubuntu 24.04 WSL2 x86-64
with Rust/Cargo 1.98.0, locked offline dependencies, the pinned llama.cpp
checkout, and CUDA hidden. The functional source extraction matched the
frozen archive. A new local 125,024-byte seed-253 fixture matched the
reference SHA-256
88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604.

    cargo test --locked --offline -p fdemailclassifier-core --features llama-cpp --lib models::tests::synthetic_cache_candidate_loads_before_atomic_activation -- --ignored --exact --nocapture

One test passed, zero failed, and the independent Cargo/WSL invocation
exited zero. The test rejected a malformed checksum-consistent replacement
as InvalidModel and ValidationRejected, retained revision 1 and the prior model
digest, reproduced the same generation output, and released the lease when
the prior model was dropped. It used the fixture-only direct handoff in
the unit test. The synthetic fixture and launcher were removed. The reusable
native source, build, toolchain and local receipt contents were retained.

The review is governed by manual FDTasks 5.13 and the exact adopted
repository and path rules bound in Tasks/items/quality/FDEC-028-independent-acceptance-review/evidence/independent-review-claim-readiness-v1.json
(SHA-256 b6146aadee65e9d04f6c400a2ce88954dc91005f37c2a03112be4ff40457161c). The header's FDTasks 5.6 identity is the mechanical
reader pin. Actual trained-model admission and rights, real email and data,
physical accelerators, deployment and release require separate authorization
and evidence.
