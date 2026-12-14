# Multilingual software verification fixture

This Codex-authored technical fixture exercises travel notifications in English,
work updates in German, shopping returns in Spanish, and course notices in
Japanese. The sample text and topic labels were invented for this software
test. The fixture contains no real message, contact, attachment, or training
row. The only approved purpose for the fixture is `software_fixture`.

The corpus binds each exact UTF-8 sample in `samples/` by SHA-256. Its
mock authority covers an invented target and one unrelated invented lineage
row, and explicitly denies evaluation and corpus redistribution for all
four cases. Author, provenance, coverage and decision evidence digests
are invented test identifiers. The source artifact digest is SHA-256 of
the four exact sample files concatenated in language-code order (`de`,
`en`, `es`, `ja`). Content IDs and shingle digests use the repository's
normalization and split feature functions with Unicode 15.1.0.

The frozen test pins are:

| Input | SHA-256 |
| --- | --- |
| Corpus | `5e953d5a30df79d695820983a782b505970f7c7e61d5c13a3880db220d6acda9` |
| Authority | `e7c098cbf56597dd324f7c45f383aa11755bb5e6e6d783dc36cc715d4e3d061e` |
| Mock target | `0d1d4d7fb66540a1f8b8129511a366d8b908a5b64271477f4e34e46c63950b99` |

Preserve the UTF-8 and LF bytes when copying the fixture. The
[intake guide](../../../docs/benchmark/fixture-pack-v1.md) gives the offline
verification commands and records public evaluation availability.
