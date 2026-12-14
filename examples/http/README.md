# Loopback HTTP adapter example

The example converts a local synthetic event payload to a single
[REST v1](../../docs/api/rest-api-v1.md) classification request. It returns
only `status` and `topics` from a validated classification v1 response. See
the [integration guide](../../docs/integrations/fdfiles.md) for admission,
retry and publication rules.

Use Rust 1.98 and a trusted curl 8.4 or newer. This example calls curl on the
local executable search path, disables its startup config and proxies, and
uses no redirects. Its fixed plaintext address is
`http://127.0.0.1:18740/v1/classify`. Confirm that the expected, trusted
embedding host owns that address before providing the bearer. The example
uses a 2-second connect limit, a 10-second transfer limit and a 4 KiB
classification response limit.

From the repository root in a POSIX shell, point standard input at a
host-owned token file whose permissions restrict access to the intended user.
The file contains only a single 32–128-character base64url bearer (without
padding), optionally followed by a newline. Keep shell tracing off and keep
the file outside the repository. The command passes no credential or message
content as an argument or environment variable.

```sh
cargo run --locked --manifest-path examples/http/Cargo.toml -- \
  examples/http/synthetic-email.json < "$ADAPTER_TOKEN_FILE"
```

With a compatible configured host, the example can emit an advisory decision
such as `{"status":"classified","topics":["work","finance"]}`.
If the standalone service owns that port, classification returns HTTP 503.
On failure the example emits no decision and prints a static diagnostic or
the numeric HTTP status only. The client makes one attempt per invocation.

The focused test exercises the executable with a local synthetic route and the
real standalone service. Keep port 18740 free before running it.

```sh
cargo test --locked --offline --manifest-path examples/http/Cargo.toml -- --test-threads=1
```
