# Local model snapshot registry

`fdemailclassifier_core::models` keeps a process-local selection of verified,
immutable snapshots from an existing, configurable cache directory. It does
not download models or write to the cache. An operator or separate trusted
installer places each file at `<lowercase-sha256>.gguf`; the expected digest
must come from an independently trusted manifest, not from the same untrusted
file. Linux and Windows are supported; other platforms fail closed when opening
a cache entry.

`Registry::prepare` opens the named regular file without following its final
symlink or reparse point, reads at most the configured number of bytes, and
verifies SHA-256 over the bytes actually retained. It returns an opaque
candidate tied to that registry. Replacing or modifying the source file after
preparation cannot change that in-memory snapshot. The root directory and its
parent directories are part of the caller's local trust boundary.

`activate` takes a candidate, the revision last observed by the caller, and
a caller-supplied validation function. It runs validation without holding the
registry lock and swaps only if validation succeeds and the revision has not
changed. `rollback` swaps the current and previous snapshots under the same
revision check. Views already held by callers keep their original bytes alive.
An invalid file, digest mismatch, rejected validation or concurrent change
leaves the active selection unchanged. Validation can complete before a
concurrent update causes `activate` to report a conflict; a caller that built a
tentative runtime during validation must release it on that error.

The selection and revision are process-local; they are not coordinated across
processes or automatically restored after a restart. The caller must configure
and revalidate its choice again when starting. Each prepared or retained
snapshot occupies memory up to the configured per-model byte limit; active,
previous, in-flight candidates and views can coexist. This limit is not a
total process-memory budget, so deployments must set it and bound concurrent
requests appropriately.

On Linux, `Snapshot::seal_for_native` copies verified bytes into an anonymous
file protected against writing, resizing and seal removal. The copy reserves
its byte length against the originating registry budget before allocation and
the reservation follows the library-managed descriptor lease through native
model teardown. `SelectedSnapshot::seal_for_native` prepares all three model
files together; an error releases all copies created by that attempt. These
copies can fail under resource pressure and do not create an inference
admission token. `/proc/self/fd` paths are valid while the owned descriptor
remains open. A caller that independently opens or duplicates a descriptor can
keep the kernel file alive outside library accounting; the budget also excludes
page rounding, kernel overhead and native model contexts, so it is not an RSS
limit.

This registry verifies bytes only. Its validation callback is a handoff for
separate model compatibility, rights and consent checks; returning `true` is
not evidence that those checks occurred. The registry does not currently issue
`inference::AdmittedModel` or activate a trained model in FDFiles. A future
integration must bind independent authority to the exact snapshot and protect
the native backend's file for its complete load/use lifetime. The synthetic
Linux cache-to-backend test demonstrates that handoff, not production admission.

## Preliminary protected native bundle

On Linux and Windows, `PreliminaryNativeBundle::prepare` retains one
`Arc<PreliminaryLanguageBoundCandidate>`, verifies the supplied v2 grant and
status, parses its prompt and security components, and holds protected copies
of its three model roles. It binds their identities to that same observation.
Only one bundle or preparation may exist for a particular candidate at a time;
dropping the bundle releases the slot after its protected files. Its `recheck`
method checks a subsequently supplied signed status against the same candidate
and grant. The caller must independently supply and protect issuer, status
digest, revision floor, clock and configuration; an observation can become
stale immediately. On Windows the staging directory must be host-controlled.

The opaque bundle exposes no model handles, paths or classifier and is not an
admission, rights decision or proof of current authority. Registry accounting
includes held snapshot and staged file bytes, but excludes parsed components,
handles, native contexts, other registries and process RSS. A host must bound
total concurrent candidates and bundles separately. Inherited bundles are not
usable after fork; their drop path is designed to leave inherited resources for
child process teardown, but this new bundle has not been tested across a fork.
The Python API does not yet expose this bundle or create an admitted session.

## Candidate private-use signature verification

`models::selected::use_authority::verify_private_use` is an offline primitive
for checking a candidate signed decision and signed revocation status. An
optional `ManifestSelection::prepare_with_preliminary_use` path checks that the
context's manifest and description digests match its exact source bytes before
checking those documents and preparing the corresponding component snapshots.
This path does not activate the registry, issue runtime admission or prevent use
of other preparation, activation or rollback paths.
It accepts bounded, canonical ASCII JSON and strict Ed25519 signatures with
separate grant and status domains. It rejects malformed or ambiguous documents,
invalid or weak keys, mismatched model or installation digests, wrong purpose,
expired or not-yet-valid records, stale revisions and revoked grant identities.
It validates that the evidence field is a digest; it does not inspect the
evidence or determine whether the issuer was entitled to approve its use.

The caller must independently obtain and protect the trusted issuer key,
expected manifest, description and installation identities, a trusted digest of
the current signed status, a rollback-resistant minimum status revision, a
reliable UTC clock and the maximum accepted grant and status lifetimes. None of
these trust inputs may be accepted merely because a model package supplies them.
The status digest covers the exact status document bytes; its detached signature
is independently checked. The verifier applies inclusive start times and
exclusive expiry times and requires a sorted, unique list of revoked grant IDs.

An integrating component must additionally verify the underlying evidence and
rights, bind the expected identities to the actual protected snapshot in use,
maintain trusted current status and recheck it before publishing each result.
The verifier's success does not establish those conditions, prove current
consent, measure model quality, authorize real mail or permit distribution.
No issuer, real key, current status source or FDFiles activation is configured
by this primitive.

The original path returns a `SelectedCandidate` that does not retain evidence
of the preliminary check or its manifest identity. The separate
`prepare_bound_preliminary_use` path retains the exact immutable candidate,
manifest and description identities, installation, issuer and grant digest.
Its `recheck` verifies the same grant against a caller-supplied signed status,
which may be newer. It is not a runtime admission or an activation path.
The caller must independently obtain a trusted issuer, current status digest,
revision floor and clock; a successful check can become stale immediately.
A future admission process must arrange fencing at use and result publication.
The v1 grant does not sign the selected language. The separate
`prepare_language_bound_preliminary_use` path accepts only a grant with schema
`fdec-private-use-grant/v2`, signed under that version's distinct domain. Its
canonical `languages` array contains 1–32 sorted, unique exact language-group
strings. Each is 1–64 ASCII alphanumerics or internal hyphens, with no adjacent
hyphens. Matching is case-sensitive and does not infer a locale hierarchy. The
check is repeated against the retained candidate's language and the same grant
on recheck; a v1 grant cannot enter this path. This is a separate opaque
preliminary type, not activation or runtime admission.

Both grant versions use the same signed v1 status and grant-ID revocation
namespace: an issuer must keep grant IDs globally unique across versions, and
the same revoked ID is rejected in both. The caller still owns trusted issuer,
freshness, time and atomic use/publication fencing. A signed language group
does not identify the language of a particular message or establish model
quality; input-language policy is separate. An unsupported calibration language
remains an abstention, not an approval.

`authenticate_status` separately authenticates a bounded canonical v1 status
for a caller-configured issuer and installation. It returns an opaque status
even when its validity interval is in the future or has expired, or when it
revokes a grant. Authentication alone does not permit use. The existing grant
verifier uses the same status authentication and separately checks the trusted
current digest, minimum revision, status lifetime and current time.
When multiple inputs are invalid at once, the first reported error class is not
a stable priority contract; all such cases remain rejected.

`StatusObserver` retains the newest authenticated revision for one issuer and
installation within one process. It rejects older revisions; conflicting signed
documents at the same revision suppress its latest observation until a newer
revision arrives. A signed future or expired newer status also displaces the
older observation. The caller must control incoming statuses and must handle
errors; signed but obsolete or premature data can cause denial of service.
An observation is not a trusted current pointer or authorization. The caller
must still obtain a trusted current digest and rollback-resistant revision floor,
check reliable time at use, and fence result publication. These in-memory
observations do not survive restart or synchronize other processes. No runtime
admission, issuer, status source or FDFiles activation is configured here.

`PreliminaryLanguageBoundCandidate::observe_verified_use` rechecks the exact
retained candidate against the same signed v2 grant, selected language and
caller-supplied status and context. It returns an opaque observation borrowing
that candidate. Its grant ID, document and evidence digests, validity windows,
status revision, issuer, installation, manifest and description are derived
from the same successful strict check and the retained candidate. The existing
`recheck` method keeps its original result type and behavior. No caller-supplied
grant ID is accepted by the new method.

This observation is not an admission or an authorization: its issuer, trusted
status pointer, revision floor and clock came from the caller, rights were not
reviewed, and it can become stale immediately. Its language is the candidate's
group, not detection of any message's language. FDFiles must still define the
identity of that candidate, recheck status and time inside its publication and
read boundaries, and use an independently configured authority. A digest or an
observation alone is not a trusted current status or a model-use grant.
