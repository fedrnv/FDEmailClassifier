# Optional FDFiles integration

Use [Rust SDK v1](../sdk/rust/README.md) directly for an in-process FDFiles
integration. The optional [REST API v1](../api/rest-api-v1.md) is a local
advisory interface for an existing trusted embedding host.

## Direct SDK and category assignment

1. Have the host independently admit the exact selected model bundle for the
   intended classification use. Verify provenance, integrity, licensing, model
   status and the applicable use grant before creating a classifier with
   `Classifier::start` or `Classifier::from_runtime`. A path or GGUF file alone
   cannot grant admission. The [stock CPU GGUF](../models/stock-gguf-v1.md) was
   verified as a technical packaging and CPU fixture. Its presence does not
   establish email quality, authorize real-mail processing or automatic sorting,
   or establish FDUpdate release readiness.
2. With the user's authorization, take a host-controlled snapshot of the exact
   item and revision. Prepare bounded plain text, HTML or MIME with the SDK.
   Check the current input and model authority before submitting the prepared
   input. Preserve the identity of the prepared input, model and applicable
   grant with the request.
3. Treat [classification v1](../api/classification-v1.md) as advisory metadata.
   An explicitly enabled local mapping can turn a recognized topic into a
   proposed category. For `unknown`, `abstained`, an unmapped topic or any error,
   preserve the original assignment. Treat priority, security assessments and
   suggested actions as hints. Never trigger a move, archive, reply, deletion,
   or other mailbox mutation from the classifier result.
4. For persisted category assignments, use the host-controlled request receipt
   and bound execution path. The SDK's `wait_bound` retains execution and input
   binding. Use the selected runtime's receipt and matching result where the
   host handles receipt issuance. At commit, the host adapter must atomically
   recheck the exact item ID and revision, the matching input/model/grant
   lineage, cancellation, and current model and input publication authority.
   Consume the receipt once. If anything is missing, changed or revoked,
   discard the result and preserve the original assignment. Unbound advisory
   results (including HTTP and ordinary async SDK results) carry no bound
   publication authority.

Keep message data and credentials in the trusted local processes and out of
logs, traces, URLs and telemetry. Cap concurrency and apply a deadline. SDK
requests and futures cancel on drop, but cancellation is cooperative. A
buffered result may already exist, so the host must still suppress stale or
canceled publication.

## Optional loopback HTTP adapter

Use the [OpenAPI v1 document](../../schemas/rest-api-v1.openapi.json) to
integrate a local process or a webhook handler that already receives authorized
inputs. The [example client](../../examples/http/README.md) sends one POST to
`/v1/classify` and emits a minimal, validated advisory decision. It starts no
listener and makes no state changes. A webhook event or bearer alone grants
no rights to an item. Keep webhook admission, event identity and deduplication
in the trusted consumer.

Only use classification HTTP when a trusted embedding host can supply an
independently admitted SDK classifier, the input-authorization callback and
an operator-provisioned bearer. The callback approves normalized input before
submission and rechecks the input and model grant immediately before the
service releases a response. Batch publication rechecks every grant. Start the
embedding with `HostClassifier::new(sdk, authorize_input).with_bearer_token(&secret)?`
and `serve(address, Some(host)).await?`. Provision distinct high-entropy
secrets from protected storage. Confirm that the expected host owns the
numeric loopback listener before supplying credentials or input. Loopback
restricts reachability and does not authenticate the process on that port.
The [loopback service threat model](../security/rest-service-threat-model.md)
describes the plaintext trust boundary.

The standalone server and [default Docker image](../deploy/docker.md) serve
metadata and always return `503 classification_unavailable` on classification
routes. Mounting a model file does not configure or authorize classification.

Send only decoded `subject`, `body` and `format` (`plain` or `html`) as JSON.
REST caps the encoded request at 256 KiB and combined subject and body at
16 KiB before and after normalization, with a 4,096-character subject cap.
A batch accepts one to eight items and succeeds or fails together. Both routes
share a listener budget of 32 admissions, replenished by one request per
100 ms. Separate limits bound running and waiting jobs. Use a smaller
client-side concurrency cap appropriate for the host.

| Outcome | Consumer handling |
| --- | --- |
| 400, 413, 415, 422 | Correct invalid JSON, request size, media type or normalized input before resubmitting. Preserve state while the input is invalid. |
| 401 | Resolve the configured bearer with the trusted operator before resubmitting. |
| 403 | Use an authorized local backend. The service denies browser Origin and preflight requests, even on loopback. |
| 429 | Honor `Retry-After` when present. Retry only while the same input revision and grant remain current, within a bounded backoff and deadline. |
| 503 | Confirm an authorized embedding host is available. The metadata-only service is intentionally unavailable for classification. |
| 504 or client timeout | Treat the result as absent. The original job may already have run. |
| Any unexpected status or malformed result | Discard it and preserve the original state. |

Explicitly renew authorization and revision checks before any retry. Bound
attempts and waiting time. Discard responses after cancellation or item
replacement. The route has no idempotency key and retrying may repeat
inference and consume listener admission. Use a host-owned operation identity
and revision to deduplicate events and permit at most one category write for
a still-current, authorized operation through the direct SDK path. Never log
raw replies or parse errors that might quote message content.
