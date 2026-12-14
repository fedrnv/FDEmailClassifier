# Private email benchmark intake

The offline adapter verifies a privately prepared batch of redacted modern email
and its canonical annotations. It opens only exact, approved redacted sample
files after checking current rights, consent, target lineage, and the intended
workspace and stage. Both stages are read-only and report fixed status codes.

**Private real cohort availability is `insufficient_data`.** The published
inputs cover software fixtures. Enron and TREC are unsupported
until a separate source-specific review and an adapter change explicitly admit
the applicable source and revision. The independent [synthetic intake](fixture-pack-v1.md)
has its own availability and can still run its software-fixture checks.

## Prepare and check an import

1. A trusted source holder verifies source-specific permissions for preparation,
   private annotation and the intended private benchmark purpose, including any
   rights held by participants or other parties. Record the exact source
   revision, artifact identity, purpose, review evidence, retention limits, and
   the consent and revocation decisions for every case. The existing
   [commercial use policy](../legal/COMMERCIAL_USE_POLICY.md),
   [audited training source registry](../legal/datasets/audited-source-registry-v1.md),
   and [consent ledger contract](../../training/manifests/README.md) describe their
   own narrower scopes. Obtain the current private-evaluation decision under
   the [corpus contract](corpus-v1.md).
2. Keep originals under the source holder's access controls. A trusted preparer
   creates fresh plain-text derivatives in a dedicated local private workspace.
   Keep the minimum text needed for label assessment. Omit headers, attachments,
   URLs and tracking identifiers, credentials, direct identifiers, quoted
   histories, signatures and unnecessary context. Review both fields for indirect
   identifiers, sensitive content and linkability. Exclude cases that cannot be
   minimized without undermining the labels or exceeding the permitted scope.
   [ICO guidance on identifiability and linkability](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/how-do-we-ensure-anonymisation-is-effective/)
   describes why disclosure review must consider indirect identifiers.
3. Put only regular files named `<case_id>.json` in the workspace's `samples`
   directory. Use opaque lower-hex case IDs and exact UTF-8 bytes. A sample has
   three fields.

   ```json
   {
     "schema": "fdec-private-redacted-mail/v1",
     "subject": "Invented routing reminder",
     "body": "The routine review moved to the next meeting."
   }
   ```

   The adapter enforces the named fields and plain-text controls. A trusted
   reviewer must independently confirm the content and exact byte digest of each
   derivative. Treat derivatives, annotations, hashes and lineage as private.
   The JSON structure and digest establish integrity within the review boundary.
4. Save the private FDEC-095 manifest as `corpus.json` in the workspace.
   Set `payload_sha256` to the exact reviewed derivative digest. Preserve the
   authorized source artifact, normalization and lineage identities according to
   the corpus contract, including known relationships and the bound transformation
   history. Keep one source artifact and one cohort per workspace. Use the
   [annotation workflow](../../benchmark/annotations/README.md) for missing
   assessments. The trusted authority binds the exact manifest, purpose, target,
   and complete disjoint training coverage.
5. The trusted operator obtains independently issued current SHA-256 pins for
   the scope and FDEC-095 authority and selects the target digest and purpose.
   Keep scope and authority outside the sample workspace and outside Git,
   controlled separately from submissions. The adapter compares exact bytes
   with the pins. Keep the current pointers and authorization under the authority
   holder's control. Recheck revocation and replace or withdraw the current pins
   whenever rights change. A valid hash of an archive is insufficient for current
   authorization.
6. Build locally with
   `cargo build --locked --offline --manifest-path benchmark/adapters/Cargo.toml --target-dir <managed-temp>`.
   Pass the trusted inputs to the binary in this order.

   ```text
   fdemailclassifier-private-benchmark STAGE WORKSPACE SCOPE_JSON SCOPE_SHA256 AUTHORITY_JSON AUTHORITY_SHA256 TARGET_SHA256 PURPOSE
   ```

   Use `import` for the prepared batch and `annotations` for the reviewed
   annotated batch. A real batch requires `private_evaluation` and
   `consented_modern`. Use `software_fixture` as both purpose and source kind
   for invented technical fixtures. A fixture grant supplies only technical
   testing rights.

## Scope record v1

The trusted operator creates the `fdec-private-benchmark-scope/v1` JSON object
after reviewing source, workspace access, intended stage and exact derivative
bytes. Digest fields use 64 lowercase hexadecimal characters. All named fields
below are required for an admitted batch.

| Field | Value |
| --- | --- |
| `schema` | `fdec-private-benchmark-scope/v1` |
| `workspace` | Exact absolute local workspace path used in the invocation |
| `stage`, `purpose` | One authorized stage and purpose from the invocation |
| `target_sha256`, `authority_sha256` | Exact independently pinned target and FDEC-095 authority |
| `corpus_sha256` | Exact private corpus JSON digest |
| `source` | `consented_modern` for a privately admitted modern-mail source, or `software_fixture` |
| `source_id_sha256`, `source_artifact_sha256` | Exact source and artifact identities bound to every case's lineage |
| `source_decision`, `source_evidence_sha256` | `granted`, `denied`, `unknown`, or `revoked`. A grant requires protected evidence binding the source and artifact to this use. |
| `issued_at_unix_s`, `expires_at_unix_s` | UTC integer seconds. Use a short window intersecting the current case permissions. Expiry is exclusive. |
| `redaction_reviews` | One object per case with `case_id`, `payload_sha256`, `decision`, and `evidence_sha256`. Each must provide a `granted` review of the exact payload digest, with evidence of the redaction and review scope. |

Keep all paths local, operator-owned and immutable during each check. Use a
restricted account and ACLs that prevent submissions from creating links or
changing the private workspace or its ancestors. Populate the workspace with
fresh files, avoid hard links and network or synchronized storage, and exclude
it from Git, caches, telemetry and backups that lack the same authorization.
The adapter rejects directory and file symlinks, Windows reparse points, and
unexpected entries in `samples`. The workspace ownership assumption is needed
for the checks to remain valid between path validation and opening files.

Scope is limited to 512 KiB, each metadata document to 64 MiB, the workspace to
1,024 cases, and each sample to 128 KiB. Checks use in-memory reads, fixed
output `import_verified` or `annotations_verified`, and exit 0 on success.
Rejection emits a reason code on stderr and exits 2. Running without inputs
reports `insufficient_data`. Omit private paths and pins from shared scripts,
terminal captures and process telemetry. The adapter produces no files, executes
no actions from annotations, and provides no model or network entry point.

End access when the agreed retention window closes or consent is withdrawn.
Remove or quarantine affected derivatives, annotations, evidence and local
copies according to the agreed handling terms, and refresh protected current
decisions before further use. Avoid crash dumps and control swap and endpoint
telemetry for the private process as part of the workstation's data handling.
Before any eventual evaluation, the responsible consumer must re-admit the
current rights and use the exact verified bytes. Classifier performance,
training and redistribution each require separate evidence and authorization.
