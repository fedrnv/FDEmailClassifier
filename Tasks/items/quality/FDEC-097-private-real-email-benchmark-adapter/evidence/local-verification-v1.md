# FDEC-097 local verification

The exact initial claim was published as
`117bb454ce23025f50720810e7033ab12e3e30cc` on
`db3fca23af96abffff969937ac96d53b2b55dd01`. The current owned claim's
[corrected readiness](readiness-v2.json) was published as
`71805f2d6658f584305f6d01af9a9bb868645669`. Its predecessor-status
sentence was corrected append-only after the first claim readback.
The source checks below bind staged tree
`6148a60f9d16aa47e122e029b713c82aa98037a5` before this evidence file was added.
Manual FDTasks 5.13 policy and repository rules hashes are
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Local checks

Checks ran in an elevated Windows x86-64 MSVC session with Rust/Cargo 1.98.0,
Windows PowerShell and Python 3.13.17 as the temporary-directory owner.
Cargo targets, final compiler scratch and license-test outputs used managed
temporary lifetimes. Both Cargo target directories and the dedicated license-test
directory were confirmed absent after their respective wrappers exited.
Existing cargo-deny 0.22.3 was matched byte-for-byte to the executable
member of the official archive with SHA-256
`244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c`.

```text
cargo fmt --check --manifest-path benchmark/adapters/Cargo.toml
cargo test --locked --offline --manifest-path benchmark/adapters/Cargo.toml --target-dir <managed-temp>
cargo test --locked --offline --manifest-path benchmark/generator/Cargo.toml --target-dir <managed-temp>
cargo test --locked --offline --manifest-path benchmark/spec/Cargo.toml --target-dir <managed-temp>
cargo clippy --locked --offline --all-targets --manifest-path benchmark/adapters/Cargo.toml --target-dir <managed-temp> -- -D warnings
cargo deny --frozen --manifest-path benchmark/adapters/Cargo.toml --config deny.toml check licenses
powershell -NoProfile -File docs/legal/test-governance.ps1
powershell -NoProfile -File training/datasets/test-allowlist.ps1
powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root <absolute-isolated-root>
git diff --cached --check
```

All commands passed. Native validation reported 208 records on the exact
claim baseline, published claim readback, staged readiness correction, and
staged source. The direct license check had two expected unused exceptions.
The final lock SHA-256 is
`106e92a43b5fc27dac405afe4ad4139d8076b1737ad30bb79a4238515b2db0ec`.
Parsed Cargo lock records matched all 76 shared entries from the FDEC-096 lock
exactly. Only the local leaf package differs. A preliminary generated lock
selected newer transitive entries and was replaced by the exact proven graph.
The final adapter tests, Clippy and license check used the resulting lock.

## AC-01 and AC-02

Five adapter CLI tests passed on invented software inputs, including a mock
consented-real admission. That mock exercises the production gate with invented
decisions and fabricated content only. The tests start from the published
[FDEC-095 software fixture](../../../../../benchmark/fixtures/spec-v1/README.md)
and create exact per-test payload and scope bytes in a disposable target path.
The baseline fixture corpus and authority SHA-256 values are
`6e1b4746e22d6637812585ac764b4051e2d4a43d21c52eeeb7e5ac0c819fe6c7` and
`46d355aa33b575f946264ba553888df8a375cde0fef539c8c668b905782c36f4`.
The exact fixture-producing test source SHA-256 is
`6c0ef57baccad5f997e5ab7bba887300f40963ae56bb0e00ec3b82d64a995444`.
The adapter verified a prepared batch and a separately sealed annotation
snapshot with new exact metadata, authority and workspace/stage pins. It used
the canonical annotation contract from FDEC-095 in both stages. The unchanged
FDEC-095 and FDEC-096 took 9 and 2 passing tests, respectively. Neither the
checker nor the generator nor their fixtures changed.

The CLI rejected stale scope and tampered authority bytes, wrong stage,
workspace, purpose and target pins, denied/unknown/revoked/expired source
scope, unsupported Enron/TREC and missing source evidence, source lineage
mismatch, missing/denied/expired consent, incomplete training coverage and
mixed cohort. Policy-rejection cases used a nonexistent sample directory to
verify that these checks preceded payload opening. Redaction tests rejected
missing and wrong-digest reviews, missing, oversized, changed, extra and
linked files, and a correctly hashed payload with forbidden header metadata.
The annotation checker rejected a noncanonical free-text annotation field.
Positive and negative checks compared complete stdout/stderr and the
private workspace contents before and after the invocation. No stage created
an output or echoed a marker, path, digest or identifier. No-argument
availability reported `insufficient_data`.

## Availability and operating boundary

Private real availability is `insufficient_data`. The published project
policies provide no current source-specific grant and case consent for a
cohort admitted to this adapter. No real mail or candidate mailbox was accessed.
The adapter is read-only. Source holders prepare exact redacted payloads and
attest review and current private use independently. Authorized annotators use
a private workspace, and the trusted operator seals reviewed annotations
under a fresh authorization snapshot. An immutable, access-controlled local
workspace and a trusted current scope/pin handoff are required. The authority holder remains responsible for reidentification risk assessment
and reviewed redaction. The project still requires a separate rights decision and complete
coverage for a specific target before any private evaluation. No training,
evaluation, public repository corpus, or model performance claim was produced.
