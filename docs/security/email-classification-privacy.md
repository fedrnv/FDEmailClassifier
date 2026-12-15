# Email classification threat model and private-data policy

Protect mail content, identity, credentials, model authority and the integrity
of classification results. The calling application is responsible for mailbox
access and deciding which messages to submit. The classifier receives untrusted
email fields or MIME from that application. Prepared text crosses into local
inference and the versioned result crosses back into the caller. Treat prepared
text, prompts, model output and any results linked to individual messages as
private. The operating system, embedding process and locally admitted model are
inside the trust boundary. For the optional HTTP interface, also apply the
[loopback REST threat model](rest-service-threat-model.md).

## Prompt injection and downstream action

Treat the subject, body, quoted text and decoded markup as data. The classifier
tests cover structural prompt handling, including supported role-marker
escaping, and validation of structured advisory output. These controls can
reject malformed output or abstain, while natural-language instructions inside
an email can still influence a schema-valid classification. Never place
credentials, other messages or authorization state in the prompt. Consumers
must apply existing host authorization and effective configured rules before
sending, deleting, moving or reporting email. Ask for confirmation where host
policy requires it. A model result grants no
mailbox, filesystem or network authority. These checks do not measure resistance
to semantic prompt injection or establish phishing reliability.

## HTML and attachments

Use the [Rust SDK preparation boundary](../sdk/rust/README.md) to extract bounded
text from untrusted HTML or MIME. The core tokenizes HTML as inert data. It omits
tag attributes and content of selected elements such as script, style and
iframe. It creates no DOM, executes no active content and fetches no resources.
MIME preparation excludes attachment and nested-message contents. The extractor
has no CSS rendering model, so browser visibility and extracted text can differ.
Treat its output as untrusted text, even when it contains decoded markup
characters. Display it through a plain-text control or escape it for the output
context. Keep original HTML out of privileged viewers and disable remote
resources if a separately isolated preview is required.

## Egress and diagnostics

Keep parsing and inference local. Deny network egress for the classification
process where the deployment supports that restriction. Use protected local IPC
or the documented loopback service if a separate process is required. Loopback
does not protect a deployment from a compromised host or a misconfigured client.
Keep message data and output out of third-party inference, telemetry, crash
reporting, support attachments, and shared storage. Explicitly approve any
separate export for the specific destination, purpose, data and recipients.
Likewise, perform model acquisition and distribution separately under their own
operator authorization, integrity and licensing checks.

Email preparation returns static errors. REST returns fixed public errors and
provides aggregate service metrics. Error redaction means suppressing input in
diagnostics. Preparation can retain addresses and other identifiers as ordinary
message text. Keep raw and normalized mail, prompts, completions, credentials,
identifiers and attachments out of logs, traces and dumps. Record only the
necessary fixed event or error code, timing and aggregate counters. Inspect
caller and deployment instrumentation for accidental capture, including error
reporters and reverse proxies.

## Consent, rights and retention

Mailbox authorization applies to the approved inference purpose. Require a
separate recorded grant and applicable rights for any reuse for training,
evaluation, sharing or redistribution. Record the exact source and revision,
verified rights holder or authority, permitted purpose, applicable consent and
its expiry/revocation state, access limits and deletion deadline. Verify current
consent and per-use license terms before admitting data. Keep evidence in
protected storage and apply the existing
[training consent and inventory controls](../../training/manifests/README.md).
For private evaluation, apply the
[redaction and case review procedure](../benchmark/private-adapter-v1.md).
A mailbox grant, local copy, removed identifier or project code license does
not supply training or redistribution rights. Stop when authority, license,
source identity, redaction or integrity is uncertain. Leave the prior admitted
model or release in place. Model redistribution requires its own license audit
and explicit operator authorization.

Default to processing live mail in memory for the request lifetime. Avoid
persistent copies in the classifier, and configure the host to control swaps,
dumps, caches and temporary artifacts as appropriate. For operational metadata
and any separately approved private corpus, define a maximum retention period
before collecting it. Limit access, enforce expiry on active copies and exports,
and cover backups with a documented expiry and restoration policy. At expiry
or withdrawal, stop further use, revoke access, quarantine affected inputs and
dependent artifacts, and remove copies under the approved deletion procedure.
Review affected derived datasets or models before further use. Record the
disposition without retaining the underlying mail in audit logs. The caller or
data custodian owns these controls. The parser and classifier do not manage
organizational retention schedules, consent records or backup deletion.

Threat background and defensive guidance are available from the
[OWASP prompt injection glossary](https://genai.owasp.org/glossary/prompt-injection/),
[Mozilla guidance on remote email content](https://support.mozilla.org/en-US/kb/remote-content-in-messages)
and the [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
