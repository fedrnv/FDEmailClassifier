# FDEC-258 closure verification

The five exact dependency license exceptions and their documented audit were
published at 8910b91ffeb8f130c35c6cb81c08b3e88195807b. This closure uses manual
FDTasks 5.13 and the prior published codex claim. The developer lifecycle
SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a,
and the exact repository rules SHA-256 is
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8. The only
changes between the checked current source and the closure base are this
task's resume records. Native qualification remains at 5.6.

Current graph source 342269291d28437e107d00fbda7af5852c40fe05 was checked locally
in Windows PowerShell with Cargo 1.98.0 and cargo-deny 0.22.2. The official
checker archive SHA-256 was
da696b3647f5a661d599807cadb13ed120e56fb421ee3ef113082c274194572c, and the
executable SHA-256 matched the earlier check
5a13d3ac867264578357be5faf8f2ec83993bd31394456083500705ca8a49f16.
The current root Cargo.lock SHA-256 was
35814ad16079376c5710498df68a454f24394f2418d4dec076dec9f2a12b7f32, and the
bindings/python/Cargo.lock SHA-256 was
b78226aaaa9792a1a9cfa87c174c8d9d45ccf2a105f816e851d3c15b8787bc37.
The deny.toml SHA-256 remained
9f65078293ba210242fbd744023e8dd2abbeb63171b29b26eae4132f5110b6fd.

| Criterion | Local verification | Result |
| --- | --- | --- |
| AC-01 | Compare current registry sources and lock checksums with the five cached archives, their exact Cargo.toml license expressions, and all seven notice blobs. | PASS. All five archive hashes and expressions matched the published audit and current locks. All seven original and current Git notice blobs matched the corresponding archive bytes and the audit hashes. |
| AC-02 | Run the two frozen commands below for current graphs. Reuse the passing preserved FDEC-025 candidate checks in [the published verification](license-policy-verification-v1.md). | PASS. Root exit 0 with the expected unused Python-only target-lexicon warning. Python exit 0. The historical isolated manifests and locks are bound by the exact published acceptance evidence. |
| AC-03 | Reuse the exact passing synthetic package, version and expression checks from [the published verification](license-policy-verification-v1.md). Compare deny.toml, docs/api/test-license-exceptions.py and rust-toolchain.toml with the original published source. | PASS. Exact BSD and LLVM pairs passed. Other package, version and license expression were rejected. The tested script, policy configuration, and toolchain pin are byte-identical in Git. |

`cargo deny --frozen check licenses`

`cargo deny --frozen --manifest-path bindings/python/Cargo.toml --config deny.toml check licenses`

The initial current-graph invocation could not find cargo-deny on PATH.
After validating the exact checker binary, both frozen commands initially
stopped at missing local cache entries, before evaluating license policy.
`cargo fetch --locked` and
`cargo fetch --locked --manifest-path bindings/python/Cargo.toml` populated
the public crate cache from the existing locks. Both commands then passed in
frozen mode. The locks and source did not change. The temporary checker
directory was absent after its scoped cleanup.

On the authorized development checkout C:\GitHub\FDEmailClassifier on
WIN-0L3H00SCSAT, `Test-Path -LiteralPath 'target/fdec258-license-fixtures'`
and `Test-Path -LiteralPath 'target/fdec258-candidate-djj99la8'` both returned
False. These are the exact paths in the source evidence bound by cleanup block
041afe69903efeb89edcd2a6c20f35320c374258. The record establishes present
absence only. The previous automated removal rejection remains binding.
No removal was retried and no attribution of prior removal is made.

This is the executor's focused verification. The enclosing objective owns
independent objective review. The permitted scope remains the five exact
dependency license exceptions. FDEC-047's broader audit, real data and model
admission, external distribution, and release remain separately governed.
