# FDEC-096 local verification

Exact published claim `bbc86f3ecfdc92bbb832961ccf4f0c73b170a793`, based
on `a45e75d0f12725dd20383f9501ab7f6fd34c3f7a`. Tested source index tree
`c65a02fe89a3ab4c2c4fdf5dc5fba5350b497ac6` before adding this evidence
and the status event. Manual FDTasks 5.13 policy SHA-256
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
Repository rules SHA-256
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

Verification ran in an elevated Windows x86-64 MSVC session with Rust/Cargo
1.98.0, Windows PowerShell, Python 3.13.17 as the test-lifetime wrapper,
and existing cargo-deny 0.22.3. The cargo-deny executable was matched
byte-for-byte against the member of the official archive with SHA-256
`244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c`.
The initial governance command could not find cargo-deny on PATH. The
exact existing tool was then located, verified and made available only
to the test process.

## Local checks

```text
cargo fmt --check --manifest-path benchmark/generator/Cargo.toml
cargo test --locked --offline --manifest-path benchmark/generator/Cargo.toml --target-dir <managed-temp>
cargo test --locked --offline --manifest-path benchmark/spec/Cargo.toml --target-dir <managed-temp>
cargo clippy --locked --offline --all-targets --manifest-path benchmark/generator/Cargo.toml --target-dir <managed-temp> -- -D warnings
cargo deny --frozen --manifest-path benchmark/generator/Cargo.toml --config deny.toml check licenses
powershell -NoProfile -File docs/legal/test-governance.ps1
powershell -NoProfile -File training/datasets/test-allowlist.ps1
powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root <absolute-isolated-root>
git diff --cached --check
```

PASS for the software portions of AC-01 and AC-02. Two pack end-to-end CLI
tests and all nine unchanged FDEC-095 tests passed. The CLI accepted exact
software metadata with no sample path, then verified the four exact payload
files in a separate invocation. The fixture corpus, authority and invented
target pins are recorded in the
[fixture README](../../../../../benchmark/fixtures/software-pack-v1/README.md).
The locked pack graph uses the exact FDEC-095 dependency graph plus the new
local package. Formatting, Clippy, dependency license checks (with expected
unused exceptions), governance, source allowlist, native task validation
(208 records), and staged whitespace checks passed.

Tests rejected wrong authority, wrong target, missing admissions, unknown
rights, a public-purpose attempt using software-only cases, incomplete
training coverage, common source identity, common source artifact, exact
normalized content and near-duplicate shingles. Those scenarios supplied
an unavailable sample path to verify that policy and overlap checks preceded
sample access. Payload checks rejected changed bytes, an extra file and an
unavailable directory. Assertions compared whole stdout/stderr and preserved
the synthetic test inputs and file set, including an unlisted test payload.
There was no materialization or payload output.

The Goal coordinator independently inspected the staged source index, checked
the exact path scope, confirmed the FDEC-095 specification and fixtures stayed
byte-stable, and checked test fixture provenance, permitted use and frozen pins.

## Source-dependent AC-01

Public evaluation is `insufficient_data`. The inputs examined were the exact
published FDE benchmark paths, approved local data policy and source-audit
metadata, FDEC-089 registry evidence, FDEC-092 training distribution/lineage
evidence, and the coordinator's read-only adjacent FDFiles fixture-metadata
inventory. FDE's published FDEC-095 fixtures contained invented metadata
only. FDFiles reply/summary fixture paths and cited test hashes supplied no
independently verified classification evaluation or Apache-2.0 redistribution
scope, authorship, or training-disjointness. No private message or corpus
payload was opened or downloaded.

The existing allowlist covers a fixed specialist seed for narrow purposes.
That seed is part of the independent training source selection and has no
standing benchmark-corpus redistribution decision. The reviewed Sinabis
10K path has a different license and a separate scoped preparation decision.
The pending or denied registry entries do not grant admission. The available
lineage and audit reports do not supply a trusted complete inventory against
which to qualify a new independent pack for the exact target. The Apache
license text establishes terms of an actual grant and cannot identify the
authorized source for this missing pack.

The new four-case set is Codex-authored software test input. Its mock
targets, decisions, annotations and feature rows support software tests
only. AC-01 allows honest unavailability for source-dependent checks.
The accepted independently authored pack itself remains undelivered.
Restart requires independently authored original multilingual pack bytes,
documented Apache-2.0 evaluation and redistribution scope for those exact
bytes, and independently trusted complete training inventory and disjointness
for the exact target. No public benchmark result, model run, corpus release
or first-closure version request was produced.

Cargo target and test output directories use managed temporary lifetimes.
The clean isolated checkout is removed after publication readback.
