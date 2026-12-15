---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-049
epic_id: FDEC-EPIC-D007
candidate_sha: f8ee8a739a92bf586df0e9a973a545596e199ec0
candidate_tree: 40b72c04d0fb3591911f60ff427cb0ac7495228f
ledger_sha: f9a7530a7bf4fec1bac634e84a45c521fbbee4b4
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 440830373c62cb1cde28432acf236ea9b1cca494f6affbc3628e03af55fddae7
gate_closure_proof_sha256: 24840dfbf93bd0d8e347ba458f459d077c46d4aed4a05b474debe0933a0e2183
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
created_at: 2026-12-15T14:15:50Z
reviewer: codex-fdec049-r001-independent
result: Accepted
---

# D007 independent acceptance review R001

**Accepted** for the frozen D007 local development candidate
`f8ee8a739a92bf586df0e9a973a545596e199ec0`, tree
`40b72c04d0fb3591911f60ff427cb0ac7495228f`. A fresh, owner-authorized
Codex context using `gpt-6.2-sol` performed this review independently of
the six implementations and of FDEC-048. The reviewer used the same
administrative development host and independently ran the Linux package
boundary checks below.

## AC-01 Exact candidate and acceptance scope

Replayed the D007 Active and membership events, including the addition of
FDEC-329 and its matching gate dependency. Verified the six implementation
members and FDEC-048 were closed, with one first-closure request for each.
Recomputed their closure proof hashes and each bound verification payload
from Git blobs. Recomputed the bindings in FDEC-048's claim readiness,
closure readiness, gate result and closure proof, and in FDEC-049's claim
readiness, against their acquisition or containing commits. The exact
gate closure is `f9a7530a7bf4fec1bac634e84a45c521fbbee4b4` and the review
claim/request is `095ff653ac867e708d50a1bb18e7628982b35600`.
The Git candidate-to-review-claim lexical name-status diff
(`git diff --no-renames --name-status <candidate> <claim>`) had 11
additions: six FDEC-048 events/evidence, its first closure request, three
FDEC-049 claim records, and the R001 request. The diff had zero changes to
product and test files and zero edits to existing candidate ledger bytes.
`git diff --check <candidate> <claim>` passed. The native review contract
pins FDTasks 5.6. The manual admission and closure use the adopted FDTasks
5.13 and exact repository rules declared in this result.

- **FDEC-043 privacy.** The policy treats extracted data and prompts as
  private and puts mailbox and downstream action authorization with the
  application. The synthetic preparation checks cover visible text,
  removal of active HTML fragments and resource attributes, and static
  diagnostics that omit input. The reviewed policy distinguishes error
  redaction from excluding identifiers from inference data, and explains
  that structured prompt and output handling cannot establish resistance
  to semantic influence. Consent, training rights, egress and retention
  are separate controls owned by the relevant host or data custodian.
- **FDEC-044 CPU profile.** Compared root Cargo manifests, lock, toolchain,
  core source, prompt and calibration fixture against the published
  product baseline `00db308d1bc624e64d634b9efc33d09ac0fa8eb4`. The sole
  difference in that path set is `crates/core/tests/security/main.rs`,
  which is outside the release-mode `--lib` build. The bound final
  benchmark source, runner and reconstructed include match the gate's
  reused input digests. The same admitted technical fixture and llama.cpp
  revision, stable toolchain and WSL guest topology support reuse. The
  final observed run records 50 advisory calls after five warmups at
  0.3554 requests/s and 4,383.49 ms p95 on that configuration, with an
  exact-fixture rejection preserving the accepted result. The first two
  runs carried a superseded metadata label and are historical observations.
  General capacity, emitted token counts, hardware GPU and quality are
  outside the measured result.
- **FDEC-045 language report.** Reviewed the fixed 119-tag roster, exact
  digest and receipt checks, compatible evaluator/model metadata,
  per-language metric checks and bounded projection. The shipped
  independent quality decision map is empty. The software oracle stays
  unsupported and the structural measurement double stays experimental.
  The gate's five local tests preserve a pre-existing report on rejected
  input and keep a rejected fresh destination absent. Actual measurements
  still require upstream admission. There is no verified language
  quality or phishing reliability claim.
- **FDEC-046 compatibility.** Compared Cargo inputs, crates, headers,
  bindings, examples and their locks, schemas, compatibility tests,
  prompt/calibration fixtures and the D006 Windows gate against
  `de0b3adc6f6d61b3a82859c30b377ec42b4d333d`. That lexical path diff
  was empty. FDEC-048 records matching toolchains and fresh v1 contract,
  HTTP and SDK-consumer checks. The Windows and Linux x86_64 evidence
  covers committed v1 artifacts, historical C11/C++17 consumers and
  named offline SDK/HTTP scenarios. The negative checks preserved
  accepted contracts and a usable live session. The matrix excludes
  ARM, macOS, GPU, actual-model behavior and Linux Docker/Compose.
- **FDEC-047 Cargo inventory and scanner.** Checked the three separate
  lock scopes, advisory-run wrapper and published six configuration
  results. The gate's repeated SBOM digest equals the exact
  CycloneDX 1.6 schema-validated bytes. The manual claim's initial
  readiness digest normalized during staging. The immutable recovery
  event rebound canonical LF readiness before implementation and left
  the original event intact. FDEC-047 ran while FDEC-046 was blocked
  on owner cleanup. FDEC-047 has no dependency on FDEC-046. Both
  members closed before the gate. The predecessor package recipe
  rejected the two lowercase notices and this development issue was
  corrected through the separately claimed FDEC-329.
- **FDEC-329 source SDK and licensing.** The current builder copies
  regular admitted Git blobs, explicitly includes only the two exact
  additional notice paths and uses a no-overwrite publication
  operation for the local archive. It preserves Apache-2.0 project
  materials and the pinned dependency notices. Independent extraction
  matched LICENSE, NOTICE and docs/legal/THIRD_PARTY.md and both
  windows-sys 0.61.2 notices to their original blobs. Every checked file
  occurred once in both archive and manifest. The audited notice hashes
  were `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b`
  and `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383`.
  FDEC-329 records historical checksum replay and rejection of other
  paths and nonregular inputs. FDEC-048 records an ordinary consumer
  build from the exact current extraction using checked locked crates.
  Native backend source, registry packages, compiled outputs, data and
  models are separately acquired.

The FDEC-048 PASS is a development integration result. All six scanner
runs reported passed bans, licenses and sources and a blocked advisory
verdict. The upstream advisory for curve25519-dalek 4.1.3 scopes the
affected AVX-512 backend to nightly builds with supporting CPUs. The
recorded pinned stable build disposition is configuration-specific.
PyO3 0.23.5 remains blocked for Python distribution on both recorded
findings. None was suppressed. Release requires separate operator
authorization, actual build/flags and artifact-specific integrity and
rights evidence. This review used synthetic technical inputs and public
source metadata. Its acceptance excludes real mail, trained weights,
actual redistribution and hosted deployment.
[RustSec Dalek advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html)
[PyO3 string advisory](https://rustsec.org/advisories/RUSTSEC-2025-0020.html)
[PyO3 closure advisory](https://rustsec.org/advisories/RUSTSEC-2026-0177.html)

## AC-02 Independent synthetic failure preservation

From the exact clean Linux candidate on Ubuntu 24.04.5 LTS WSL2 x86_64
with Git 2.43.0, GNU tar 1.35 and gzip 1.12, executed:

```bash
bash scripts/package/rust-sdk.sh "$candidate" "$scratch/candidate.tar.gz"
bash scripts/security/verify-rust-sdk.sh "$candidate" "$digest"
bash scripts/security/verify-rust-sdk.sh "$candidate" "$all_zero_hex_digest"
bash scripts/package/rust-sdk.sh "$candidate" "$scratch/candidate.tar.gz"
```

The first two invocations exited zero. The verifier independently
recreated both archives, checked their common gate digest
`2e28035f8ab370a58d43623f0e1a514909a66b8030dc5f660fdbae57872a2fd9`,
and validated the manifest after extraction. The third invocation exited
1 with an explicit SHA-256 mismatch and empty stdout. The fourth exited
1 with an occupied-destination error and empty stdout. The original
archive still matched the exact gate digest. A separate extraction
verified its candidate identity, strict checksums and notice blobs.

## Execution deviation and cleanup

The first PowerShell-to-WSL invocation lost quoting on its scratch
variable and created the exact shallow checkout in the Linux
administrator's home. The new Git directory's birth time, exact
candidate and clean tracked index established its identity. The
4,140 tracked leaves were checked as regular and confined. The
reviewer moved the checkout into a private ext4 scratch, removed only
the introduced Git-index paths from the original directory, compared
pre-existing untracked inventories before and after, and relocated
the new Git metadata into the scratch. Cleanup and absence
of the introduced Git directory were verified. The exact-source
verification then ran in the private scratch, which was removed.
The Windows worktree stayed clean before append-only closure and is
eligible for ordinary removal after remote readback. The owner
checkout and earlier task roots are outside the cleanup boundary.
