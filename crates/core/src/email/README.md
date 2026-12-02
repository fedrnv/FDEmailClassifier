# Email preprocessing v1

`email::from_mime` accepts a byte slice containing an RFC 5322/MIME message;
`email::from_fields` accepts already-decoded subject and body fields with an
explicit plain or HTML format. Both return only the subject, body and explicit
truncation flags. They do not log or provide `Debug` for message contents.
This is not PII removal: the returned text can still contain private data and
must be handled accordingly.

The default maximum is 2,000,000 input bytes, 4,096 normalized subject
characters, 200,000 normalized body characters, 100 MIME parts and 20 nested
containers. Callers may choose smaller positive limits. Raw MIME is rejected
when it exceeds its byte limit; it is never cut in the middle of a MIME
structure. Normalized subject and body are truncated at Unicode character
boundaries and their flags must be considered by the caller. MIME also has
fixed limits of 1,000 parsed headers, 50,000 input lines and 8,000,000 decoded
body bytes. Empty bodies and malformed, ambiguous or unsupported encodings are
rejected with static errors that do not contain source text.

Multipart alternatives prefer plain text; HTML is used when plain text is not
available. Attachments, filename-bearing parts and nested messages do not
contribute text. HTML is tokenized as inert data, without loading URLs or
executing anything. Tags, attributes, comments and content inside `head`,
`script`, `style`, `iframe`, `object` and `template` are omitted. This is not a
visual browser renderer and does not evaluate CSS or remove all text hidden by
styling. Plain text is never interpreted as HTML.

Whitespace is collapsed after NFC normalization using Unicode 16.0.0, matching
the pinned training normalizer's Unicode version. Shared synthetic fixtures are
checked independently against `training/scripts/normalize_email.py`; this is
not a claim that every malformed MIME or HTML input is interpreted identically.
Runtime limits can truncate normalized text, whereas the training ingestion
path rejects oversized examples. The caller must handle truncation explicitly.
The output remains untrusted and the later prompt layer must escape or isolate
it; preprocessing does not infer a category or execute mailbox actions.
