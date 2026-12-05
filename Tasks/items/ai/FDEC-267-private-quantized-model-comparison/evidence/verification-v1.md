# FDEC-267 verification

Candidate source revision: `5d7cdaa` on published main. Developer policy:
FDTasks 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`;
native task validation retains its actual 5.6 compatibility boundary. Tests
ran locally and on the owner-authorized CPU-only project VPS, not in hosted CI.

| AC | Local evidence and outcome |
| --- | --- |
| AC-01 | Independent review of the narrow private-use assessment and exact input/tool identities passed; see `private-quantization-assessment-v1.md` and `quantization-results-v1.md`. No general use or distribution grant is implied. |
| AC-02 | Six distinct root-private candidates were converted, structurally inspected and hashed, with original hashes verified unchanged. Q8 and Q4 sizes and protected aggregate identities are in `quantization-results-v1.md`. No pruning, importance matrix, historical data or real mail was used. |
| AC-03 | Six isolated provider CLI runs and three isolated encoder CLI runs succeeded on the same invented subject/body. The independently checked observations, identity checks and limitations are in `provider-comparison-v1.md` and `encoder-comparison-v1.md`; these are not an SDK or quality qualification. |

The provider test exercised strict v1 parsing and cross-field validation using
the hash-bound SDK parser; the encoder test checked a finite 1,024-element
vector. Independent reviewer `integration_gap_review` checked the protected
aggregates, journals, calculations and boundaries without publishing model
outputs, vector entries or guessable hashes. A separate `rights_review` agent
reviewed the limited private conversion assessment. Their findings were applied
before the corresponding runs and publications.

Focused checks: Python `ast.parse` passed for the source verifier, conversion,
inspection, provider and encoder scripts. Both launcher scripts passed `sh -n`
on the VPS. `git diff --check` passed. The first quantizer preflight failed on
the upstream tool's valid nonzero help exit; its corrected candidate passed
before conversion. The first provider startup detected an inherited journald
socket and stopped before model file access; the changed launcher and harness
passed independent review before the six successful v2 units. These failures
were not retried unchanged.

The technical and authority boundaries in the three reports remain open:
these new hash identities are not admitted to the production runtime, the
single synthetic input cannot establish accuracy, the encoder CLI differs from
SDK feature extraction, and no mailbox use, deployment, release or distribution
is authorized by this task's completion. Further profile, memory and quality
work remains necessary for the owner's requested optimizations.
