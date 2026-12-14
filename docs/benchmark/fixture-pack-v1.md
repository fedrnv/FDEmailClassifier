# Benchmark fixture pack intake

Use the local Rust checker to validate a synthetic fixture pack against the
[FDEC-095 corpus contract](corpus-v1.md). Supply the corpus manifest and current
authority independently of the exact authority digest, target digest and
intended purpose obtained from a trusted source. The preparer must have
verified exact source bytes, author/provenance evidence, scope, handling of
sensitive data and disjointness against the complete training inventory for
the target. A claimed license, submitted digest or unchecked metadata cannot
establish that evidence. The checker has no source or admission override.

Build from `benchmark/generator/Cargo.toml` with `cargo build --locked --offline`
and an operator-managed temporary target directory. The binary accepts:

```text
fdemailclassifier-benchmark-pack CORPUS_JSON AUTHORITY_JSON AUTHORITY_SHA256 TARGET_SHA256 PURPOSE [SAMPLE_DIRECTORY]
```

Use `software_fixture` for technical tests and `public_evaluation` only with
independently verified evaluation and redistribution grants. The checker is
for synthetic packs. Keep consented real evaluation in its separate protected
cohort. With only metadata arguments the checker gives `metadata_accepted`
on success and opens no sample files.

With an explicit sample directory, the same metadata must pass before any
directory or sample access. Put only regular files named `<case_id>.json` in
the directory, one per admitted case. The checker rejects missing, extra,
linked or tampered files and verifies every sample's exact SHA-256 before
emitting `payloads_verified`. Metadata documents and individual sample
files are limited to 64 MiB each. Use an operator-controlled local directory
and keep all inputs stable during the check. The checker exits 2 with a
fixed reason code on rejection. It emits no payload, identifier or path and
does not create or overwrite anything. Any future consumer must use the exact
verified bytes or reverify them before use. Byte integrity does not certify
rights, semantics, sensitive-data screening or hidden lineage independence.

## Reproduce the software check

After building, run these two commands from the repository root with the
binary available on the command path.

```text
fdemailclassifier-benchmark-pack benchmark/fixtures/software-pack-v1/corpus.json benchmark/fixtures/software-pack-v1/authority.json e7c098cbf56597dd324f7c45f383aa11755bb5e6e6d783dc36cc715d4e3d061e 0d1d4d7fb66540a1f8b8129511a366d8b908a5b64271477f4e34e46c63950b99 software_fixture
fdemailclassifier-benchmark-pack benchmark/fixtures/software-pack-v1/corpus.json benchmark/fixtures/software-pack-v1/authority.json e7c098cbf56597dd324f7c45f383aa11755bb5e6e6d783dc36cc715d4e3d061e 0d1d4d7fb66540a1f8b8129511a366d8b908a5b64271477f4e34e46c63950b99 software_fixture benchmark/fixtures/software-pack-v1/samples
```

The [software fixture](../../benchmark/fixtures/software-pack-v1/README.md)
uses Codex-authored messages and labels. It exercises only the intake and
integrity contract. The automated CLI tests exercise denied and unknown rights,
wrong pins, incomplete training coverage, exact-source, exact-content and
near-duplicate overlap, changed bytes and unexpected files on invented data.

## Public evaluation availability

**Status: `insufficient_data`.** The published repository benchmark fixtures
and the reviewed local source records supply no qualifying independently
authored, original Apache-2.0 multilingual pack. The [source audit](../legal/datasets/audit-2026-11-20.md)
and [registry](../legal/datasets/audited-source-registry-v1.md) record narrower
decisions. The exact triage seed is scoped to specialist classifier training
and evaluation and appears in the independent training source selection.
Its Apache-2.0 declaration does not make it disjoint from that training source
or admit it for redistribution. The other registry entries have different
licenses, incomplete evidence or unresolved source rights. Technical Codex
messages and labels remain software-only under the [data usage policy](../../training/augmentation/DATA-USAGE-v2.md).

Public evaluation requires exact independently authored sample bytes, a
verified Apache-2.0 grant covering the pack, separate evaluation and
redistribution decisions with any required notices, and a trusted complete
training inventory demonstrating source, artifact, normalized content,
thread/family and near-duplicate disjointness for the exact target. The
project's [commercial use policy](../legal/COMMERCIAL_USE_POLICY.md) and
[Apache License text](https://www.apache.org/licenses/LICENSE-2.0) govern their
respective scope. No benchmark quality result is available.
