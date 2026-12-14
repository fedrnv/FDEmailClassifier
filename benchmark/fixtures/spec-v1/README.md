# Supplied software verification fixture

The two JSON documents are original, Codex-assisted technical fixtures. All case
metadata, labels, source/target identifiers and mock decision evidence are
invented. There are no sample email payloads or real authorization records.
The only permitted use in the fixture is `software_fixture`. It cannot support
model training, model evaluation, corpus redistribution, or quality claims.

The authority pins the exact corpus bytes. The local Rust tests pin the exact
authority bytes independently and inject an explicit clock for fabricated consent
scenarios. Keep the corpus and authority fixture files in LF for stable hashes.

See the [corpus contract](../../../docs/benchmark/corpus-v1.md).
