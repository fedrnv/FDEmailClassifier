# Independent benchmark corpus v1

The [corpus schema](../../benchmark/spec/corpus-v1.schema.json) defines a frozen
metadata manifest for one cohort. The [authority schema](../../benchmark/spec/authority-v1.schema.json)
defines protected, current admission and training coverage for its exact bytes.
Version 1 uses the [classification v1 schema](../../schemas/classification-v1.schema.json)
for the twelve topic labels, priority, independent spam/phishing/malware assessments,
and advisory action. Initialize schema resolution from these local files.
The checker enforces the additional cross-record and evidence rules described here.

A case has an opaque SHA-256-form case ID, cohort, canonical annotations, and the
private provenance identifiers listed below. The case ID must be unique within the
manifest. `provenance_evidence_sha256` binds the protected case history.
Record its exact source revision and row or authoring procedure, origin,
transforms, shared ancestry and license/scope review there. `payload_sha256`
binds the eventual exact sample bytes. A consuming
adapter must verify that hash before use. The checker reads the two metadata
documents only. It never opens sample payloads, resolves input paths from JSON,
runs a model, or performs an advisory action.

Use assessed labels for scoring. Classified topics carry observed topical labels.
An unknown or abstained topic, unknown priority, and unknown security assessment
do not count as negative labels. A case must explicitly mark `action_assessed`.
An unassessed action uses the canonical `review` fallback. An assessed action
requires a classified annotation and an independently supported advisory label.
The [annotation mapping contract](../taxonomy/annotation-mapping-v1.md) explains
how uncertainty and advisory fallbacks differ from observed source labels.

## Trusted rights and cohort decisions

The operator selects the purpose, exact target digest, and exact authority
SHA-256 from the current protected authority. Comparing to a pin establishes
document identity. Actual admission requires a qualified preparer to verify
the source, authorship, authority, scope and retention conditions. Do not use
a pin supplied by the corpus author or recompute one to approve an unknown
submission. Refresh the protected authority when rights, provenance or consent
change, and recheck admission at use. The checker never retrieves audit material
or treats a hash, license string or software license as a legal determination.

Each case's decision binds the author evidence and separate software-fixture,
evaluation and redistribution decisions to that exact manifest. A grant needs
the applicable evidence SHA-256. Missing, denied and unknown rights prevent
the requested use. Preserve underlying evidence privately. The operator must
adjudicate against the [commercial-use policy](../legal/COMMERCIAL_USE_POLICY.md),
the [audited source registry](../../training/config/audited-source-registry-v1.json),
and applicable [fixture-only data restrictions](../../training/augmentation/DATA-USAGE-v2.md).
A software-fixture grant never authorizes model evaluation or training.
Public evaluation requires both evaluation and redistribution grants. Model
training and distribution rights are handled under their own boundaries.

| Cohort | Allowed uses under this contract |
| --- | --- |
| `synthetic` | `software_fixture` on technical fixtures. `private_evaluation` with separately admitted evaluation rights. `public_evaluation` also requires verified redistribution rights. Consent field absent or null. |
| `consented_real` | `private_evaluation` only. Requires evaluation rights and a current case-specific explicit evaluation-consent grant. |

The preparer verifies real consent, revocation and evidence through the
applicable protected source authority and records a case-specific decision.
The training [consent ledger contract](../../training/manifests/README.md)
sets the baseline for protected, revocable and purpose-specific decisions.
Real evaluation is a separate purpose-specific admission; this checker neither
signs that training ledger nor grants permission to access consent evidence.
A consent window uses integer Unix seconds in UTC and includes its issuance
instant but excludes expiry. Future-issued, malformed, missing, expired,
revoked/denied and unknown decisions are rejected. The CLI uses the actual
system clock. Historical pinned grants must not be used as current authority.

Cohorts use separate manifests, authority, and eventual results. Never place
real case IDs, exact per-email hashes, features, annotation rows, evidence or
private metadata into public Git or reports. Treat content fingerprints and
even small-shingle hashes as sensitive. Public real-cohort outputs are limited
to authorized aggregates under separate review. If such a cohort is unavailable,
record the specific unavailable decision and retain permitted software-fixture
checks. An empty corpus reports `insufficient_data`. Software-fixture acceptance
provides no measured model quality or evidence of real-world accuracy.

## Complete training coverage and overlap

Each target needs a protected inventory of all input rows in the training
lineage used to produce it, across the represented training sources and revisions.
Include derived or augmented inputs and trace them back to their origins.
Cover supervised training, adapters, and any project data used to fit, tune or
select the evaluated artifact. An unknown foundation or other unresolved
training lineage is a coverage limitation. If complete coverage for the stated
target and claim cannot be established, leave it unavailable instead of
submitting a partial index. An [independent source audit](../../training/config/independent-training-sources-v1.json)
helps identify the known source set. A registry or summary on its own does not
enumerate all actual inputs. A trusted holder attests completeness and binds
its evidence digest, the exact evaluated target digest and its approved use.
No self-attested corpus claim may substitute for that authority.

The `fdec-training-splits-v1` profile uses the same canonical verified
normalization, Unicode data version and `unicode-alnum-5gram-jaccard80/v1`
feature semantics for both sides as [the split implementation](../../training/splits/split_data.py).
Coverage evidence must name the normalization and split implementation identity,
Unicode version, feature policy and identity domains used. Use one canonical
source identity across its revisions. Keep the same domain and canonicalization
for names and relationship IDs on both sides. A preparer may apply the same
protected domain-separated, equality-preserving keyed transform on both sides
for private equality comparisons. Do not publish those private transforms,
keys or underlying lookup values.

| Lineage field | Match that rejects a candidate against any training input |
| --- | --- |
| `source_id_sha256` | Same canonical source, independent of revision or display name |
| `source_artifact_sha256` | Same source artifact bytes, even through a new source alias |
| `content_sha256` | Same canonical normalized email content |
| `thread_sha256`, `family_sha256` | Any shared thread or template, conversation, derivation or other known family identity in its domain |
| `shingle_sha256` | At least 80% Jaccard similarity over the distinct normalized Unicode alphanumeric five-character shingles |

Derive exact digests and features from the same verified versions of the bytes.
Supply all known transitive thread and family relationships, with empty lists
only when evidence establishes there is no applicable known relationship. Sort
the lists by digest and remove duplicates. The checker rejects repeated case
identities, exact or near-duplicate content within the benchmark, and any exact
or near overlap against training. Different test cases may share a source. The
threshold is inclusive and the bounded comparison cannot silently skip a match:
documents over 64 MiB, malformed coverage, or more than 2,000,000 candidate
comparisons reject. The near-duplicate rule detects lexical similarity under
this profile. It does not certify paraphrase, semantic, translation, or hidden
source independence. Preparer review must resolve known possible links or
exclude that cohort for that target.

## Offline checker

Build the local Rust checker from `benchmark/spec/Cargo.toml`, with the locked
dependency graph and a managed disposable Cargo target directory. The binary
takes these positional arguments.

```text
fdemailclassifier-benchmark-spec CORPUS_JSON AUTHORITY_JSON AUTHORITY_SHA256 TARGET_SHA256 PURPOSE
```

A successful admission prints `accepted` on stdout and exits 0. A rejection
prints a fixed code on stderr and exits 2. Diagnostics intentionally omit input
paths, parser details, records, hashes and source values. Treat rejection as
no admission. Do not expose this trusted operator interface as a membership
oracle or publish its private diagnostics. The checker writes no files.

The [verification-only fixture](../../benchmark/fixtures/spec-v1/README.md) is
invented metadata. Run the tests with
`cargo test --locked --offline --manifest-path benchmark/spec/Cargo.toml --target-dir <managed-temp>`.
This is the data specification for the [benchmark roadmap](ROADMAP.md).
