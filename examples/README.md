# Local build examples

Run `cargo run --locked -p fdemailclassifier-example` from the repository root.
The example prepares a fixed synthetic message and validates bounded SDK
configuration. It also compiles synchronous and asynchronous public Rust API
callers without loading a model or starting an HTTP service. It performs no
inference; a host must supply independently admitted models to classify mail.
See the [Rust SDK v1 guide](../docs/sdk/rust/README.md). C ABI and C++ examples
follow FDEC-030/031.
