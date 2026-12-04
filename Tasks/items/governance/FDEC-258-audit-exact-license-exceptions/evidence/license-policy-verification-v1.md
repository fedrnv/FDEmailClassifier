# FDEC-258 local verification

Candidate base: `3b4fc63f92f9871f4bce2f75e78e199aeeb8d6da`. Developer policy SHA-256: `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. Windows local environment; cargo-deny 0.22.2 executable SHA-256 `5a13d3ac867264578357be5faf8f2ec83993bd31394456083500705ca8a49f16`.

Candidate inputs (SHA-256 of exact working bytes):

- `deny.toml`: `9f65078293ba210242fbd744023e8dd2abbeb63171b29b26eae4132f5110b6fd`
- `docs/api/dependency-audit-bsd-v1.md`: `9bb4e96810c3c522653148070d72311fe94601fadc108c937e0a9441dc0a40af`
- `docs/api/test-license-exceptions.py`: `b6510425fe8b66186d624e516f2bb573473dc5b8f6ffa06da20b4e2e36c8601e`

## Results

- Exact five registry archive SHA-256 values match the respective candidate/current lockfiles. The seven preserved license files match the corresponding archive contents byte for byte; the documented license file hashes were checked locally.
- `cargo deny --frozen check licenses` in the current root: PASS, with expected warnings for three exceptions not present in that graph.
- `cargo deny --frozen --manifest-path bindings/python/Cargo.toml --config deny.toml check licenses` in the current checkout: PASS, with expected warnings for two candidate-only exceptions.
- The same two frozen commands passed in a minimal isolated manifest workspace constructed from the preserved FDEC-025 stash, with the current proposed deny.toml. The candidate root lock SHA-256 was `f480e183c62688635dc51d21408c31f48d4c1ba878e6afdf777c28050fcb4bfd`, candidate Python lock `a7da90531ddf2ed2c754d88ee8cd6be93fd369a2fb0db42dc45d712b8c263085`, and candidate core manifest `6a70e17a32597e06aab96a56cc6e43734387efcb0cd2fe2b33b06cf6d54e21af`. This checks the dependency graphs, not source compilation or actual model use.
- `python docs/api/test-license-exceptions.py`: PASS for exact BSD and LLVM pairs; other package, other version, and other license expression rejected. The first run failed because Windows cp1252 could not decode diagnostic output; the test was changed to explicitly decode UTF-8 before the passing run.
- The initial Python graph check rejected the previously undocumented target-lexicon expression. The scope was explicitly amended, its exact archive and license audited, and the changed candidate passed afterward. An unchanged failed candidate was not retried.
- `git diff --check` initially passed for tracked changes. Full staged `git diff --check` reports upstream trailing whitespace and a final blank line in four unmodified license files; those exact bytes are intentionally preserved. `git diff --cached --check -- . :!docs/api/dependency-notices` passed for all other staged content. All seven staged notice blobs match their recorded archive hashes.

## Limits and cleanup

The check allows exceptions by package name and version; it does not authenticate origin by itself or replace a complete graph, security, reproducibility or distribution review. FDEC-047, model rights and actual admission remain open. No real mail, trained weights or credentials were used.

The two FDEC-258 synthetic fixture directories under `target/fdec258-license-fixtures` and `target/fdec258-candidate-djj99la8` contain about 45 KB in total. The attempted removal of these exact directories was rejected before execution by automatic policy review (`blocked by policy`); do not retry or bypass that rejection. Both directories remain, with no unique model or private material. Cleanup is unresolved.
