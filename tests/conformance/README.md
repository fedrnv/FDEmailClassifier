# Cross-language SDK conformance

Run the contract locally on Windows x64 with the repository Rust toolchain,
Clang targeting MSVC, CPython 3.13, cached Cargo dependencies, and a local
Python wheel built with the test-only synthetic feature. To build the wheel
with an installed maturin, use an output directory of your choice.

```powershell
$python = py -3.13 -c 'import sys; print(sys.executable)'
maturin build --offline --locked --manifest-path bindings/python/Cargo.toml `
    --features synthetic-fixtures --interpreter $python --out <wheel-directory>
py -3.13 -I -B tests/conformance/run.py --wheel <wheel-file>
```

The runner builds the C ABI DLL offline and links separate C11 and C++17
consumers. The C++ consumer uses the public wrapper. The Rust consumer uses
the public SDK input, settings, and typed request/result APIs with the
fixed-input worker. The Python consumer installs the supplied wheel offline
and uses the public classifier and request APIs after injecting the test-only
native fixture. A temporary directory contains all builds and the wheel
installation and is cleaned before success is reported.

All four use the built-in synthetic message with the same subject and body.
Each adapter observes a full v1 classification, rejects zero attempts,
classifies again, rejects an empty body, and classifies again in the same
session. A separate process owns the blocking fixture for cancellation because
the synthetic worker reservations are process-local. The comparison
ignores JSON object key order and checks all field names and values, including
the order of arrays. It checks per-language error identities for each scenario.

| Scenario | Rust SDK | C ABI | C++ wrapper | Python |
| --- | --- | --- | --- | --- |
| Zero attempts | `InvalidSettings` | `FDEC_INVALID_LIMITS` | `Error(FDEC_INVALID_LIMITS)` | `InvalidInputError` |
| Empty body | `EmptyBody` | `FDEC_INVALID_INPUT` | `Error(FDEC_INVALID_INPUT)` | `InvalidInputError` |
| Cancelled request | `Cancelled` | `FDEC_CANCELLED` | `Error(FDEC_CANCELLED)` | `CancelledError` |

Rust's feature-gated fixture owns the message and accepts validated settings.
The Rust test verifies invalid settings and missing input before submission at
the public SDK input boundary. The C, C++, and Python adapters submit these
cases through their session APIs. All success and cancellation responses come
from real SDK requests. The deterministic worker requires no admitted model,
mail data, services, or network access.
