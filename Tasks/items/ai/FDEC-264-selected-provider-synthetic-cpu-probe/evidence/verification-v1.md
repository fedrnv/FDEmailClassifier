# Selected-provider private CPU diagnostic

On 2026-12-05, after the published claim and the scoped use assessment in
`private-diagnostic-assessment-v1.md`, the owner-authorized Ubuntu 24.04 WSL
ran `python3 provider_probe_v1.py` against the two selected merged provider
GGUFs, sequentially. The script checked root-only archive and model file
permissions; verified the previously authenticated manifest, classifier
description and prompt-contract hashes; and checked the pinned CPU executable
and both provider SHA-256 identities before loading. Engine and provider
identities were checked again afterward. The script has SHA-256
`8a755933c2fca73d52b924e96eae7510d85ed4ff2d40d77470b8a3e99a3a0255`.

One wholly invented subject and body were serialized in the production-style
canonical message and authenticated system prompt. The CLI's one-final-LF
removal was accounted for. The pinned CPU build was run with two threads,
2,048-token context and batch, greedy temperature zero, 512 maximum generated
tokens, 300 seconds maximum wall time per provider, a 4 GiB virtual-address
limit and a 4 MiB output-file limit. The limit is not an RSS guarantee. Output
and logs remain in a private root-only directory; no generated text is here.

| Provider | Exit | Wall time | Peak RSS | Raw stdout | Identity after run |
| --- | --- | --- | --- | --- | --- |
| 833_step650 | 0 | 19.78 s | 1,503,836 KiB | 193 bytes | unchanged |
| 1234_step960 | 0 | 21.88 s | 1,504,104 KiB | 190 bytes | unchanged |

Neither run timed out. The script's check of the *entire* stdout as a single
JSON value returned false in both cases. Independent agent review of the
private outputs found one JSON object followed by the CLI's `[end of text]`
marker and whitespace in each case. The objects were independently checked for
the required v1 schema fields, valid values, no extra or duplicate keys and
cross-field rules; each was classified with one topic. The marker is consistent
with the pinned CLI's EOG path, but stdout alone does not provide strict
token-level proof of the finish reason. The only warnings in either log were
the expected absence of GPU support in this deliberately CPU-only build; the
review found no log indication of truncation or failure.

This verifies two component-level responses for one artificial input. It does
not exercise FDFiles, the Python binding, the combined route and fallback, the
base encoder, specialist heads or calibration; it does not prove classification
quality, a token-level finish reason, mailbox authority, current historical
record consent, full classifier admission, distribution rights, or release.
The original FDEC-087 return contract remains open. `git diff --check` and a
Python syntax parse passed for the added diagnostic script.
