# Python binding (development)

This isolated PyO3 workspace builds a local typed wheel without HTTP. It exposes
the strict version-1 result contract and the existing bounded email preparation.
`Classifier()` without a bundle fails explicitly. A trusted host can use
`Classifier.from_host_bundle(bundle, signed)` to consume the protected bundle
and start the selected CPU runtime. The binding does not independently grant
model rights or authority to process mail and never downloads a model.
The host may pass `model_roles=("provider_833", "base_encoder")` to select
any nonempty subset of `provider_833`, `provider_1234` and `base_encoder`;
omission or `None` selects all three. Supply a tuple of distinct plain strings;
order does not change the selected profile. Invalid roles are rejected before
the bundle is consumed. The selected roles are fixed for the session. A
missing security encoder yields unknown security assessments; a security-only
profile abstains on general categories. The selected subset and its quality
must be independently qualified. Pass `model_roles=roles` to
`prepare_candidate(...)` to retain only those model snapshots. Every omitted
model file is still streamed and checked against its manifest digest and size,
but its bytes and handle are not retained; all small metadata remains checked
and retained. The candidate cannot later stage an omitted model. Omitting this
keyword preserves the original full-candidate behavior. Pass the same roles to
`candidate.prepare_native(signed, model_roles=roles, ...)` to create protected
native copies only for those roles; omission or `None` stages all three. A
session may start any nonempty subset of the staged roles, but cannot load a
role whose protected copy was not staged. Pass the intended session roles to
`bundle.start_host_controlled(..., model_roles=roles)` or
`Classifier.from_host_bundle(..., model_roles=roles)` as well; omission at
either step requests the full profile.

On 64-bit Linux, `prepare_candidate(..., shared_model_snapshots=True)` streams
each retained model into a sealed file shared by candidate and native runtime.
It avoids a second protected model copy and counts each retained model once in
the snapshot budget. Omitted models are verified without a retained snapshot.
The option is off by default and fails closed on unsupported platforms. It
does not qualify a model, establish accuracy, or measure total process memory.
Closing a session signals its active work and affects all queued requests;
`Classifier.submit(...)` returns a `ClassificationRequest`. Its `result()`
waits once and its `cancel()` signals only that request, including from another
thread. A result already returned cannot be retracted; `classify(...)` remains
the synchronous convenience method. The host must establish actual permission.

Build locally with the pinned maturin version in `pyproject.toml`. The optional
`synthetic-fixtures` feature builds a test-only wheel exposing fixed-input
fixtures, including the selected Rust worker; omit it from normal builds. The
test-only session exercises the regular Python submit path but rejects every
raw input except its fixed synthetic subject and body before normalization; the
worker itself constructs those constants and accepts no caller mail. The test
result has the ordinary result shape and must be kept in isolated synthetic
tests, never used for mailbox decisions. A synthetic pass does not qualify a
model.
No wheel, dependencies, model or dataset is approved for redistribution by this
scaffold. Do not log prepared email or raw result inputs.

The current candidate was exercised with CPython 3.13 on Windows and Linux.
A Python 3.14 `abi3` forward-compatibility build failed to compile with the
pinned PyO3 version; Python 3.14 is not qualified for this binding. Use a
verified Python 3.13 environment until a separately tested update is available.

`StatusObserver(issuer, installation)` exposes the core's preliminary signed
status authentication and in-process revision ordering. `issuer` is an explicit
32-byte Ed25519 public key and `installation` is a lowercase SHA-256 hex string;
both must come from independently trusted administration. `observe(status,
signature)` accepts immutable bytes and authenticates a bounded canonical v1
status under its domain. Invalid input, authentication failure, and rejected
observation raise static errors. Callers must fail closed on errors rather than
falling back to an older status. `snapshot(grant_id)` returns one consistent
`(revision, digest, revoked)` tuple, or `None` when no status is observable,
including an equal-revision conflict. Its lowercase grant ID is a SHA-256 hex
string. The result can become stale as soon as it is returned.

Authentication is not freshness or permission: a validly signed future or
expired status is still observable. The observer retains state only within one
process; it is not a trusted current-status pointer, persistent rollback guard,
model admission or an atomic fence for FDFiles publication. Issuer authority,
rights, trusted digest and clock, grant validity, status updates and commit-time
checks remain separate requirements. No issuer or actual model is configured by
this interface.

`prepare_candidate(cache_dir, max_file_bytes, total_bytes, manifest,
expected_manifest_sha256, description, language, signed)` prepares immutable
snapshots and returns a `PreliminaryCandidate`. The exact `SignedUseInputs`
dictionary supplies the issuer public key, signed grant and status plus their
signatures, independently expected manifest, description, installation and
current-status digests, minimum status revision, UTC check time, and maximum
grant/status lifetimes. `candidate.observe_use(signed)` repeats the v2 check
and returns a read-only `PreliminaryUseObservation` tied to the same retained
candidate. Its grant ID comes from the signed grant; it is not caller-selected.
The observation holds the candidate's snapshots until the last reference drops.
Neither type can be constructed directly or used to start inference.

The caller must source the key, expected digests, status pointer, revision
floor, clock and cache location from trusted administration. Manifest digest
matching is not a manifest HMAC verification, legal review or model admission.
The observation can become stale immediately; recheck current inputs at every
use, publication and read boundary. The caller must independently verify rights
and message-language policy. No real model or issuer is configured here.

For a host-controlled session, `submit_bound` returns an opaque
`BoundRequest`. Its single-use `wait()` releases the GIL and returns an opaque
pending result; it does not expose a classification. After waiting, `bind`
consumes that result and its matching receipt, checks the exact normalized
subject and body, and checks a new signed observation from the supplied retained
candidate. A successful `BoundResult` retains that candidate. Its
`classification_json(signed)` repeats the candidate and identity check before
returning strict JSON. The result and request types have no public constructors
or serialization. Once `bind` begins executing, a rejected result is consumed;
argument dispatch errors can occur before that point. These operations do not
log message text or its digest.

For a partial profile, pass the same explicit `model_roles` to both
`pending.bind(..., model_roles=roles)` and
`result.classification_json(signed, model_roles=roles)`. Omission means the
full profile, so it cannot accept or read a partial-profile result. Invalid
role syntax is rejected before `bind` consumes the pending result; a valid
but mismatched profile fails verification and consumes it. Profile checks do
not replace the host's trust, freshness and publication-fence obligations.

The host must itself associate the captured input and request with the exact
mailbox lease, own the trusted candidate, key, current status pointer, revision
floor and clock, and repeat these checks at the atomic publication boundary.
Caller-supplied signed inputs are not independently trusted by this SDK.
The host-controlled constructor binds the worker to the same retained snapshots;
the host must still establish rights and current authority independently.
The result can be read repeatedly, cancellation after completion cannot retract
it, and expiry or revocation can occur after any observation. A separate
publication fence must enforce one-time consumption, cancellation and status.
Neither these Python objects nor private fields sandbox arbitrary code in the
same process. Normal builds expose no synthetic factory; `Classifier()` without
an explicitly supplied host-controlled bundle still fails closed.

One loaded native extension instance can retain at most one preliminary
registry, including all observations that keep it alive. Separately loaded
copies of the native library do not share this limit. The caller sets explicit per-file and total
snapshot budgets, capped at 8 GiB; this limits registry snapshots only, not RSS,
native contexts, other processes or the operating system. Smaller machines may
require a lower budget; actual model size and available memory are not qualified
by the synthetic tests. The cache path must be an administrator-approved local
directory. Rejecting relative and UNC paths cannot detect mapped network drives,
network mounts, junctions or other remote filesystem configurations.

Do not fork while candidates or native operations are active. A child created
after the module was imported must immediately `exec` a new interpreter or
`_exit`, without using inherited handles; candidate APIs reject changed process
IDs and inherited snapshot resources may remain allocated until exec/exit.
Budgets are per loaded extension instance, not a cross-worker memory limit.

For a local CPU-backed build, make CMake and a supported C++ toolchain available,
point `FDEC_LLAMA_CPP_DIR` at the clean, pinned llama.cpp checkout required by
the core build, and enable `native-cpu`:

```powershell
$env:FDEC_LLAMA_CPP_DIR = '<pinned-llama-cpp-checkout>'
maturin build --locked --manifest-path bindings/python/Cargo.toml --features native-cpu
```

The opt-in build feature `native-cpu-small-ubatch` limits causal CPU physical
microbatches to 512 tokens while retaining the configured context. Non-causal
CPU contexts use a full physical batch. It can be combined with
`native-cpu-avx2`; it is not enabled by `native-cpu` alone. Validate model
results and resource use for the resulting build before deployment.

The separate opt-in build feature `native-cpu-q8-kv-cache` requests Q8_0
key and value caches and Flash Attention for CPU contexts. It may be combined
with the CPU microbatch and AVX2 features. It changes runtime numerical
calculations, not the model files; incompatible models or backends fail to
open rather than silently reverting to the default cache. GPU contexts and
the default `native-cpu` build are unchanged. This experimental option is not
qualified for a particular model or for real-mail decisions. It was tested on
Linux CPU only; other targets are not qualified. Validate quality, security
decisions and resource use before considering deployment. The corresponding
Rust core feature is `llama-cpp-q8-kv-cache`.

The core verifies the checkout and builds the CPU backend with CUDA disabled.
Without `native-cpu`, the extension is a development scaffold without native
inference. Even with it, opening a session requires the host-controlled bundle
path and independently established authority. Enabling the feature does not approve
weights or license the resulting wheel for distribution.

## Host-controlled topic-only CPU session

`prepare_topics_candidate(cache_dir, max_file_bytes, total_bytes, manifest, signed)`
accepts the closed `fdec-topics-only-package/v1` manifest and the distinct
`fdfiles-private-topic-classification/v1` v2 grant. The snapshots come from
the two verified cache entries for provider 833 and its evaluated prompt.
The guarded CPU entry accepts the retained 833 model digest. Deterministic
test models require the explicit synthetic fixture build.
Use the normal `native-cpu` build and an administrator-approved local cache.
On Windows pass an administrator-controlled local `staging_dir` at startup
and budget for the protected model copy. Linux uses a sealed native snapshot.

```python
candidate = prepare_topics_candidate(cache, file_cap, total_cap, manifest, trusted_prepare_use)
session = candidate.start_host_controlled(trusted_start_use, staging_dir=windows_staging_or_none)
try:
    request = session.submit_bound(subject, body, trusted_submit_use)
    pending = request.wait()
    result = pending.bind(subject, body, candidate, trusted_bind_use, request=request)
    classification = parse_result(result.classification_json(trusted_read_use))
finally:
    session.close()
```

The requests, pending values and bound results are opaque. The request is
required at binding even when two submissions contain identical text.
Supply the exact original subject, body and HTML flag. `wait()` and `bind()`
consume their input once. `cancel()` also invalidates pending and bound
values that the host has yet to read. A closed session invalidates unread
results. Startup and inference use the existing bounded CPU controls.
The session accepts only its startup status digest and rejects a backward
check time. Restart with fresh trusted authority when the current status changes.
A result carries all valid topics or abstains without topics. Priority and all
security assessments are unknown, and the action is always review.

The host must independently obtain all trusted inputs at the indicated use
points. It owns the mail lease and the final atomic publication fence for
current authority, cancellation and one-time consumption. Native topic
results are advisory and cannot authorize publication or mail actions.


### Compact Inbox topic model

On Linux and Windows, `prepare_compact_topics_candidate(artifact, signed)` opens
the versioned compact learned artifact from bytes. It runs in the standard
wheel without a native GGUF feature. Start its host-controlled session without
a staging directory. Submit one message and bind the result using the same API
shown above. The existing 16 KiB combined subject/body input limit applies.
The compact model emits one advisory topic or abstains. Priority and all
security assessments are unknown, and the action is review.

The caller supplies current signed use inputs from trusted host storage.
The exact artifact SHA-256 occupies the grant's manifest field. The grant's
description field identifies the versioned feature contract, and its v2 topic
purpose includes language scope `und`. Preparation copies validated weights
into memory and each result is fenced against the exact candidate and current
authority. Treat the result as advisory and use the host's atomic publication
fence before applying it to an Inbox item.

The original synthetic training and fixed independent acceptance scenarios
are in the [training](../../training/inbox-topics/) and
[benchmark](../../benchmarks/inbox-topics/) directories. The measured fixture
covers English and Russian. Production accuracy on mailbox data was outside
that evaluation.


## Opt-in shared quantized CPU host

On 64-bit Linux, build with `native-cpu-shared-lora` to expose the versioned
shared Q5/Q8/Q4 Rust host through Python. Add `native-cpu-avx2` and
`native-cpu-small-ubatch` only on compatible CPUs after validating the exact
build. The ordinary wheel does not expose this backend. No model or permission
is supplied by the feature.

`prepare_quantized_candidate` takes the same selected manifest and description
as the existing preparation API, a separately authenticated lineage record,
and independent signed uses for the original and derivative. `model_roles`
selects any nonempty subset of the three existing role names. A
`QuantizedClassifier` consumes that candidate once. By default it uses the
CPU adaptive 1280-to-2048 context and two threads; set `adaptive=False` for a
fixed context, or supply bounded context and thread settings explicitly.
Requests return an exact-input-bound result, support cancellation, and can be
rechecked on the same worker. Resource permits remain held until the worker
actually exits. Neither completion nor recheck is an authorization to publish.

The host must authenticate the issuer, initial UTC, current signed statuses,
rollback floor and input permission independently, and must deliver both fresh
observations through `update_uses` as they change. A local process remembers
authenticated status revisions and rejects rollback or same-revision conflict,
but it cannot discover revocations or preserve a rollback floor across restart.
It advances the supplied UTC conservatively from Linux boot time, including
local suspend, and rejects clock errors, overflow and process changes. The
initial time can already be stale and an externally paused VM or untrusted host
clock is outside that guarantee. The caller must fence current authority and
publication atomically, and use externally trusted time and durable rollback
protection. After fork, exec a new interpreter; do not use inherited objects.
