# Sequential Inbox topic timing

Install the targeted release SDK wheel in an isolated environment with
CPython 3.13 and OpenSSL. Run from the repository root with a fresh work
directory. The example pins one CPU on Linux.

```sh
taskset -c 7 python -B benchmarks/inbox-topics/run.py --workdir /path/to/owned-run --verify
```

The harness fits the model, prepares an isolated signed installation and
starts one host-controlled worker. It records preparation and startup
separately, then records three disjoint warmup messages. The 52 fixed
invented Inbox messages contain English and Russian, plain and HTML bodies,
and inputs up to approximately 16 KiB. Each is submitted once.

The monotonic timer starts immediately before the single-message SDK call.
It includes input normalization, inference, request receipt and current
authority checks, output serialization, decoding and validation. There is
one request in flight with a two-second worker timeout. The run records
each sample, including errors and timeouts, then checks that the arithmetic
mean is at most 60 ms and the maximum is at most 150 ms. Any sample error
fails acceptance. The report also includes topic outcomes and abstentions,
artifact and corpus hashes, native library identity, and worker settings.

Verification exercises invalid signed inputs, the one-candidate budget,
wrong input format and request identity, cancellation, and change of the
trusted status pointer. The harness signs with an ephemeral, locally scoped
issuer for invented inputs and discards its private key.
