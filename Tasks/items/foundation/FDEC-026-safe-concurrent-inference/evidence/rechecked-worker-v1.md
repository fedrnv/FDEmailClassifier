# Retained protected transfer in the selected worker

Execution baseline: `0f78ecb`. The private selected CPU worker can now load all
three models from one rechecked retained transfer and keeps that transfer as a
worker-owned security source. Native models and prompt references are destroyed
before the transfer; the legacy preparation slot also outlives all owned
components. A rejected transfer recheck makes the retained security source
unavailable. The adapter has no normal-build call site and does not provide a
public model admission or authorize real inference.

The caller still needs an independently trusted host, fresh clock and current
status and rollback checks at use and publication. A preliminary observation
can become stale immediately. Startup stop remains cooperative; it does not
interrupt a native call already in progress, and a check/call race persists.
No claim is made for post-fork runtime safety.

## Verification

- Windows x86-64: the native CPU integration test
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1` passed, 1 test, 87.76 seconds. It starts the worker from a
  protected transfer, checks retained snapshot leases and slot, exercises both
  retained security heads with deterministic synthetic providers and rejects a
  failed recheck. The test binary preceded only a non-functional clippy
  attribute and accompanying comment on the enum.
- The same test preserves actual native-loader failures for missing model paths
  in the legacy route. The new retained route separately injects failure before
  the second or third native call, after opening previous native models. It holds
  the first and second loads at a test barrier across timeout, checks the slot,
  leases and three reservations remain held, then checks cleanup and retry.
  This is not a test of interruption of a hung native load.
- Linux VPS: the same CPU test passed on the source exported as
  `c5d732d18f21135a9f94d92ae412d66f44d3764e87019370e81791d9e990277f`,
  followed by a rerun with the non-functional clippy attribute and comment.
- Windows selected runtime tests passed 15, with one fixture ignored; doc tests
  passed 14. Windows clippy with synthetic fixtures and warnings denied,
  formatting and `git diff --check` passed.
- The fixed random technical GGUF has SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
  llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`. The fixed
  32-dimensional random GGUF cannot establish trained-model quality. No trained
  weights, private email, CUDA, or mailbox access were used.
- Initial Linux compilation failed on the `Arc<SealedLease>` to trait-object
  coercion; changing to method clone fixed it. Windows clippy first rejected the
  large enum, then rejected the remaining size difference after boxing the
  retained transfer; the owned variant remains inline with a documented lint
  allowance. Subsequent checks passed.
- An independent agent identified and prompted correction of an early release
  of the legacy slot, an overly strong validity comment, and missing retained
  security and partial-load checks. Its final review found no further concrete
  blocker; it did not run tests.

Normalized source SHA-256 values:

- `crates/core/src/models/selected/manifest/native_preparation.rs`: `aeedba39134ea1c950e01fa28f4697bf527b46b34d8880b92903f8442fa024ed`
- `crates/core/src/runtime/selected.rs`: `d65983ba741bbf753f623498ef0f583bd09a5c3df35a79e6eca6f8050e827678`
- `crates/core/src/runtime/selected/synthetic.rs`: `bcb304fc7a774e640fafe83cc267fe8eeaa8bfa4c8f2eec52329b7a420874f25`
- `crates/core/src/runtime/selected/tests.rs`: `f4925531ed7767c955a98be30dc6a9e23e1d311fcbad376856810ede04501e3a`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `6f285b6d84ea45e02b1e02ff4752d638d07c93ea6ba2ee70854aebdd043a1f81`

This preparation does not establish FDFiles integration, rights, model
admission, trained-model inference or release readiness.
