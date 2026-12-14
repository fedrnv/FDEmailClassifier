# FDEC-098 local verification

The exact owner claim was published and read back at
48c70f68019c9b8b81474b9edf4349ba48a1787e on 0371563f8bd9a9ced00783edf4d5bef9db4f09d5. The checks bind published source 89cce1244a818d565e9786e7269c0dd80effe027
and tree e3d619df9a7a4e11b0f4e3edb013d5f6dccca3cd. Executed in elevated Windows PowerShell with Rust
and Cargo 1.98.0 on x86_64-pc-windows-msvc.

## Commands and outcomes

~~~text
cargo fmt --check --manifest-path benchmark/runner/Cargo.toml
cargo test --locked --offline --manifest-path benchmark/runner/Cargo.toml --target-dir <managed-temp>
cargo test --locked --offline --manifest-path benchmark/spec/Cargo.toml --target-dir <managed-temp>
cargo clippy --locked --offline --all-targets --manifest-path benchmark/runner/Cargo.toml --target-dir <managed-temp> -- -D warnings
cargo deny --frozen --manifest-path benchmark/runner/Cargo.toml --config deny.toml check licenses
powershell -NoProfile -File docs/legal/verify-governance.ps1 -Root <absolute-isolated-root>
powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root <absolute-isolated-root>
git diff --cached --check
~~~

The focused runner tests passed (one unit and six CLI). Upstream corpus
admission passed (eight unit and one CLI). Formatting, Clippy, locked
licensing, source governance and native scope/history validation passed.
The native validator covered 208 records on the exact claim baseline,
on the staged claim, and on the staged source. The direct license check
reported two unused exceptions. The managed license fixture exercised
missing/corrupt license bytes, blocked distribution and unknown-license
inclusion using the repository verifier, with unchanged NOTICE. This
reproduced the four negative scenarios of test-governance.ps1 under a
managed temporary lifetime.

An initial compile stopped on two test JSON macro expressions. The test
expressions were corrected before all final tests passed. The first
license invocation found no cargo-deny on the default PATH. Final license
checks reused the previously verified cargo-deny 0.22.3 executable and
compared it to the executable bytes of the archived package with SHA-256
244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c.

The exact runner lock SHA-256 is
0426ccbe658339c9cb77a8933a138666f376b16d5add1543ea7958b879a91d7a.
The diff against the upstream FDEC-095 lock adds only the local runner
package. The reviewed source stayed under benchmark/runner,
benchmark/metrics and docs/benchmark.

## AC-01 and AC-02

The independently derived arithmetic oracle verifies topic work and
travel F1 at 2/3 with pooled TP=2, FP=1, FN=2, micro F1=4/7, all-12
macro F1=1/9, and gold-supported macro F1=2/3. It checks per-topic
confusion, priority/action matrices, security independence on topical
abstention, Wilson intervals for coverage and decided-clear false-positive
rates, and separate unresolved bounds. Its two scored spam probabilities
yield Brier .05 and ECE .2. The tests verify language sample counts and
fixed microsecond timing summaries. The oracle is entirely invented for
software verification, including elapsed values and probabilities.

The fixed published software-pack example separately produced identical
stdout over two runs. Its report SHA-256 is
c31431fa07e83d2c601ac1f645e25b699a358746a68346a4aa454964703275bd.
The scope digest is
eac0c8494ab22dcee24641f3907fd3efbfc0e66f2fc50534e4c21727ed1b7c49
and fixed prediction bytes digest is
585b3583af1bbb8ba4be847d5fb79e15de62b6250142484be258fc38574f5395.
Both bind the exact FDEC-096 software corpus and authority. The
oracle test source SHA-256 is
f050967192d4cbf31a65590f697de25b0b384fb30835930769f9abc6bf249288.

The CLI rejected stale or mismatched scope, corpus, authority, config
or prediction identity, missing measurement evidence, attempted purpose
escalation, denied and unknown rights, malformed and oversized input,
duplicate or unadmitted IDs, and missing predictions. Fixed rejection
diagnostics excluded the marker, file paths and case IDs. The no-input
result reported insufficient_data. An unassessed corpus provided no F1
or Wilson interval, and absent typed probabilities and timings were
reported unavailable. Model-purpose window tests exercised valid, early,
expired and missing authority windows with a synthetic clock.

## Availability and cleanup

Public and private real model evaluation remains insufficient_data. The
software fixture grants no real evaluation or public release rights.
The runner accepts no raw text and executes no model, tuning, training,
hosted action or publication. FDEC-084 owns report disclosure review.
FDEC-096's eligible public data blocker remains unchanged.

Cargo target and license test directories used Python TemporaryDirectory
ownership and were verified absent after the wrappers exited. The exact
verified source publication was read back before the owned implementation
worktree was removed, and its physical absence was checked before adding
closure. Earlier denied workspaces and user files remained outside cleanup.
