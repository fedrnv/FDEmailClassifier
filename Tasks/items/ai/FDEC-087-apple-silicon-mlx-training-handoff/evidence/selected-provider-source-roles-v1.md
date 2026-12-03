# Selected-provider source roles

On 2026-12-03, the previously authenticated selected-classifier package
manifest and the two authenticated historical split manifests were inspected
read-only. The provider entries in `evaluated-classifier/dataset-manifest.json`
identify the same pinned `Kamisori-daijin/email-datasets-20k` artifact as the
only source of the 833 and 1,234 training records respectively. For each split,
the canonical source identities in the separately supplied provenance record
were hashed using the producer's `split_data.digest` convention and matched
against the source digest of every assignment. Aggregated results:

| Fit | Training | Validation | Test |
| --- | --- | --- | --- |
| FDEC-215 / `833_step650` | 833 Gemma-source records | 330 triage-seed records | 150 Sinabis records |
| FDEC-223 / `1234_step960` | 1,234 Gemma-source records | 330 triage-seed records | 150 Sinabis records |

All three identities matched their corresponding recorded source grants for
both `commercial_training` and `evaluation`; a grant in the split describes an
authorized source/purpose combination, not how many records occupied each role.
The role counts above therefore refine the earlier source-grant summary; they
do not establish that all three sources trained either general provider. The
150 test identities are the same set in both fits, as previously verified in
`selected-provider-current-review-boundary-v1.md`. Source identities and
aggregate counts were printed; no private record identifier, email, annotation
or key was printed or committed. No source was replayed.

The earlier pinned Gemma-source audit describes the publisher's Apache-2.0
declaration, uploader-declared Gemma 3 generation, limitations of origin and
screening evidence, and separate review obligations. The current
[Gemma terms](https://gemma.ai/resources/terms/) distinguish outputs from model derivatives
and impose conditions on derivatives; the actual applicability to this exact
classifier must be assessed rather than inferred solely from the dataset label.
Neither the source card nor this role mapping grants current record consent or
approval to distribute the trained weights. Historical and current terms are
not assumed identical.

The evaluated package also contains separately trained spam and phishing
specialists. Its source-scope metadata references FDEC-181 and FDEC-161 as
accepted controls, but the selected specialist scopes contain more training
support than those earlier control reports. Their full selected-fit source and
rights lineage is not established by the general-provider table above; do not
equate the controls with the final specialist training inputs. The wider
1,653-record held-out evaluation is another separately documented cohort and
must not be conflated with the 150-record selected-fit test split.

This comparison narrows the next model-use audit and does not replace current
consent, authenticated review, licensed model-use assessment or the trusted
admission bridge. No new signatures, model use, real-mail processing, CUDA,
FDFiles activation, public release or task closure occurred.
