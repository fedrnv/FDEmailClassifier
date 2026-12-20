---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-057
epic_id: FDEC-EPIC-D008
candidate_sha: 03fac957e18c6a25af4d00f636ba68a5eb676939
candidate_tree: 869600595b17f79d538ffad0bfa4893f19ab8dbd
ledger_sha: 623e8edbb08e44671c09f6bd4f59ac0f1388c875
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: d9877d995352aa420a723e8fcc64da148eaf4d94f737b3931b7d31185a8b168a
gate_closure_proof_sha256: 0d51a1fd593d568b6485df5beb49bcf09767ecbecdbb73c1ab65626958369deb
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
created_at: 2026-12-20T20:48:49Z
reviewer: codex-fdec057-r001-independent
result: Accepted
---

# D008 independent acceptance review R001

**Accepted** for the frozen local development candidate 03fac957e18c6a25af4d00f636ba68a5eb676939,
tree 869600595b17f79d538ffad0bfa4893f19ab8dbd. A fresh owner-authorized Codex context using
gpt-6.2-sol conducted this Level-0 review independently of the six D008
implementation sessions and FDEC-056. It used the same administrative
development host and only published source, bound task evidence and local
synthetic fixtures.

## AC-01 Exact candidate and distribution boundaries

The candidate, gate completion and review claim form a direct commit chain.
The frozen candidate to published claim diff has exactly eleven additions,
all D008 task records, review request or first closure request.
Git whitespace validation passed. Recomputed all seven member closure-proof
digests from the latest Done events, their 15 verification entries, all
seven first requests, 14 gate result references, 29 claim readiness
references, and 202 gate claim, closure readiness and closure proof
references against the pertinent Git revisions. Independently checked the
historical FDTasks 5.6 pin, current 5.13 policy and repository rules. The
raw UTF-16 gate console matched SHA-256
01ddffe995098679181613178b33707ee596b8a00761bdb19020d338703283fd and recorded
a successful final gate. The audit initially decoded the console as UTF-8.
The corrected read used its UTF-16 BOM and the same raw digest.

- **FDEC-050 build graph.** The active workflow inventory contains build
  and cleanup only. Build requires manual dispatch on main and grants
  contents read access. Its reviewed runner paths install the pinned Rust
  toolchain, compile locked Rust targets, link C and C++ consumers, build
  a locked wheel with a hash-pinned maturin tool, and construct and hash
  packages in runner-local storage. The workflow invokes no task tests or
  publication stages. The exact Windows development build and C/C++
  links are carried forward by unchanged inputs. FDEC-050's Linux and
  macOS matrix evidence is static. FDEC-053 supplies separate native
  Linux x86_64 evidence. The Windows development invocation used Python
  3.13.17, while the hosted matrix pins 3.12.10.
- **FDEC-051 verifier.** The winning offline Cargo invocation used the
  Rust 1.98.0 locked release-verifier manifest with the declared offline
  cache importer. Five contract tests covered versioned manifest parsing,
  external key and detached signature, exact artifact bytes and expected
  platform, ABI and model format. The same locally built verifier served
  the two local archive consumers. The frozen verifier uses its locked signing library.
- **FDEC-052 FDUpdate.** The publisher template is under docs and dormant.
  Its checked recipe uses protected source, approvals and digest inputs,
  the explicit release environment and constrained job identity. The
  stager cross-checks the exact signed artifact, compatibility and source
  with the approval and requires code license evidence. Model staging
  additionally requires distinct rights and admission references and a
  protected exact model digest. Independently checked the pinned local
  FDUpdate tree, publisher, lock, vendoring configuration and all three
  fixture inputs. The gate's shared archive passed production staging
  and the socket-blocked peer's request/receipt and retry checks. The
  separately accepted official backend tests used their own synthetic
  assets, which independently cover persisted state and scope. The model
  evidence applies to synthetic admission, rights and identity handling.
- **FDEC-053 SDK and code distribution.** The retained 330,489-byte archive
  and outer receipt match their exact digests. Inspected all 213 regular
  archive members and the complete 212-entry inner inventory without
  extraction. All 210 tracked payloads matched the producer and current
  Git blobs, and the producer package recipe was unchanged. LICENSE,
  NOTICE, third-party notices and the artifact-local dependency inventory
  are present. The gate exercised unsigned and signed GitHub dry-runs on
  the same staged SDK bytes. The separately tested synthetic registry
  targets bind exact platform, approval and inventory metadata.
  License evidence in these checks is synthetic. Actual redistribution
  requires artifact-specific scope and authorization. The retained D007
  advisory disposition remains applicable, including the Python wheel
  block. Local availability and advisories do not confer release rights.
- **FDEC-054 cleanup and rollback.** The cleanup workflow is manual,
  executes its inline Node script with Actions write permissions, validates
  all pages before deleting, keeps the exact ten-day boundary and newer
  artifacts, tolerates HTTP 404, and stops on other errors. Independently
  executed the reviewed workflow graph fixture and all seven mocked
  cleanup tests. Rollback is reviewed using its unchanged runbook and
  exact-input checkpoint. Operational approval and recovery evidence are
  separately required.
- **FDEC-055 ledger.** The winning console identifies the local fixture
  and confirms item and Epic allocation, replay and reclosure, local
  concurrent refresh and rejection without moving authoritative fixture
  state. The tracked main ledger was unchanged between candidate and
  review claim. The actual build and cleanup jobs never invoke the
  allocator.

FDEC-342 makes D008 the local development acceptance boundary. Planned
D016 retains separate authority and qualification for FDUpdate setup and
activation, code/SDK and separately admitted model issuance, GitHub Release
and registry release, plus its own real-receipt gate and independent
review. This review used no production configuration, credentials, actual
weights, private data, hosted actions or external release destinations.

## AC-02 Independent rejection and preservation

From an elevated exact-LF Windows worktree at the published claim, verified
the executable inputs are byte-identical to the frozen candidate. Ran
the frozen archive check against the retained archive and a disposable
same-length changed copy using Python 3.13.17. The copy failed explicitly
with "SDK archive identity differs". The negative fixture and original
archive and receipt retained their digests.

Ran the exact frozen CLI with Node 24.22.1 and a synthetic archive-only
plan for 0.0.9.10:

    node scripts/publish/dry-run.cjs --dry-run CANDIDATE ASSET_DIR

The valid copy reported issuance disabled and matched the exact producer,
archive length, archive digest and outer receipt. Replacing the copied
checksum digest with zeros caused exit 1, empty stdout and an explicit
asset checksum mismatch. The same manifest, package and synthetic receipt
bytes were preserved after the rejection. The original archive and
receipt were rechecked after scratch cleanup. The signed tamper rejection,
target-specific model rejection, and stage cleanup used the exact gate
evidence.

The independent archive, FDUpdate publisher digest, workflow and preflight
fixtures were removed. The worktree remained clean before recording
append-only closure. It is eligible for ordinary Git removal after
exact remote readback.
