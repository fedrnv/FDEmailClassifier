# Loopback REST service threat model

The optional REST listener binds to numeric loopback. It assumes a trusted
operating system, host process and SDK model-admission implementation. The
listener accepts numeric loopback Host values on origin-form requests and
ignores forwarding headers for trust decisions. Loopback restricts network
reachability. Other processes on the same host can still reach the listener.

Use the HTTP interface from a trusted local client and keep the listener
behind the host's network boundary. Traffic is plaintext HTTP. An actor who
can inspect host memory, intercept loopback traffic, or obtain the credential
through another tool can replay it. The listener provides static bearer
credential verification. Host compromise, TLS, proxies and OAuth issuance
are outside this interface's trust boundary.

Generate a different secret per service instance using a cryptographically
secure generator, for example 32 random bytes encoded as unpadded base64url.
Token validation checks length and alphabet. Entropy depends on the operator's
generator. Load the secret through the embedding host's protected storage
and share it only with intended clients. The server stores its SHA-256 digest
and compares fixed-length digests in constant time after bounded syntax checks.
Provision a replacement credential and restart the listener to rotate it.
Send the credential only in the Authorization header. Avoid command lines,
URLs, cookies and logs when handling the credential.

The listener denies any Origin header, including same-origin, opaque null and
cross-origin values, and rejects preflight requests. It emits no CORS allow
headers. Metadata is available locally without a credential subject to the
same host and origin restrictions. A local program can create arbitrary HTTP
headers, so bearer verification and the host's input and model authority
checks remain required for classification.

An authenticated client can consume the aggregate request budget. One
per-listener limiter covers both classification routes without tracking
client addresses, tokens or origins, and admission rejection happens before
JSON or model execution. Existing request size, batch size and job capacity
limits also apply. The limiter shapes authenticated classification traffic.
It provides no client fairness, connection-level throttling or general
protection against a local process exhausting host resources.

HTTP errors and service diagnostics omit credentials, origins and email
content. Treat local client logs and any instrumentation outside the service
as separate sensitive-data boundaries.
