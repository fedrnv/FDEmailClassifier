# Local inference backend

The default build contains the version-independent API but does not link a
native model runtime. Loading a model returns `BackendUnavailable`. Enable
`llama-cpp` to compile the CPU adapter against a clean local llama.cpp checkout
at the revision pinned in `models/export-runtime-v1.json`. The build checks
every tracked source file against the pinned Git tree before and after
compilation, rejects hidden index changes and unexpected ignored files, and
verifies the license. It does not download source or models. CMake and a C++17
toolchain are required.

For Linux x86-64 hosts that support SSE4.2, AVX, AVX2, FMA, F16C and BMI2,
the separate opt-in `llama-cpp-avx2` build enables those instructions in the
CPU backend. The Rust loader checks CPU and operating-system support before
calling the backend and fails closed if a feature is unavailable. This option
does not automatically select or download another build: use the ordinary
`llama-cpp` build on other hosts. The Python binding exposes the equivalent
`native-cpu-avx2` build feature; its existing `native-cpu` feature remains the
portable build. These options do not change model admission or authorize real
email processing.

An additional opt-in `llama-cpp-small-ubatch` feature limits a causal CPU
context's physical microbatch to 512 tokens while retaining the configured
logical batch and context limits. Non-causal CPU contexts retain a full
physical batch, as required by the pinned backend; GPU contexts are unchanged.
It may be combined with `llama-cpp-avx2`. The Python binding exposes the
equivalent `native-cpu-small-ubatch` build feature, which can be combined with
`native-cpu-avx2`. Neither feature is enabled by default. Different batch
shapes can change numerical results and performance, so validate the resulting
build and models before choosing it for a deployment.

The Linux-only `llama-cpp-shared-lora` feature builds an internal experimental
CPU ownership primitive for one sealed base and independent LoRA/security
contexts. It composes with the CPU options above and is disabled by default.
It exposes no public model handles, does not alter the selected runtime, and
does not qualify an adapter for general classification. Signed role binding,
resource accounting and an independently authorized host path are required
before it can be used by a classifier.

The accelerated artifact assumes every CPU on which the operating system may
schedule the process provides these features. Do not inject a higher CPU target
through Rust or C/C++ toolchain flags unless the resulting artifact is separately
qualified for its deployment hosts. A runtime rejection is not an automatic
fallback to the portable artifact.

```sh
cargo test --locked -p fdemailclassifier-core --features llama-cpp-avx2 inference
```

On Windows, for example, set `FDEC_LLAMA_CPP_DIR` to the verified checkout and
place the Visual Studio CMake directory on `PATH`, then run:

```powershell
cargo test --locked -p fdemailclassifier-core inference
cargo test --locked -p fdemailclassifier-core --features llama-cpp inference
```

To exercise an actual model load without private data, create a local random-
weight technical GGUF and set `FDEC_TEST_GGUF` to its path. Run the explicitly
ignored local test:

```powershell
cargo test --locked -p fdemailclassifier-core --features llama-cpp cpu_load_tokenize_and_generate_deterministically_on_technical_model -- --ignored
```

On Linux, the additional `cpu_loads_a_sealed_linux_file_descriptor` ignored
test copies the technical fixture to a sealed in-memory file and loads it via
`/proc/self/fd`. It verifies CPU inference, write rejection and descriptor
lifetime. This exercises an integration option for the future registry; it
does not implement registry admission or approve real model data.

On Windows the internal loader can also consume a protected registry snapshot
by handle. It retains the snapshot and its budget reservation for the model's
lifetime and excludes concurrent loads from the same snapshot. The ignored
`windows_exclusive_snapshot_loads_native_and_retains_budget` test exercises this
path with the same technical fixture; it does not admit a production model.

The adapter exposes no upstream native layouts. It owns the native model and
context, uses an exclusive mutable borrow for inference, limits input, context,
output and threads, clears context between requests and emits no prompt or
model output in diagnostics. Generation is local and greedy. Returned bytes are
untrusted and must be validated by the classification layer; the backend does
not execute mailbox actions. Tokenization permits special tokens for the
reviewed model prompt. The selected evaluated classifier uses a guard bound to
the protected model identity and loaded vocabulary to reject special tokens in
untrusted input without changing the text; the legacy classifier escapes angle
brackets. The guard fails closed for unknown models and requires callers to
trust any custom `Model` implementation.

The guard scans the vocabulary and tokenizes the input again per request. On
Linux it also hashes the sealed model when loading it. Measure startup time and
request latency with the admitted models before a pilot; synthetic tests do
not establish production throughput.

A Linux operator may deliberately build a separate private native artifact with
additional, independently reviewed tokenizer-guard identities. Set the
build-only `FDEC_PRIVATE_GUARD_FILE` to an absolute, owner-only regular file and
`CARGO_TARGET_DIR` to an absolute owner-only directory. The UTF-8 input begins
with `fdec-private-guard/v1`; each following line is `general <sha256>` or
`security <sha256>`, where the digest is 64 lowercase hexadecimal characters.
It accepts one through sixteen distinct, nonzero identities and rejects invalid,
duplicate or ambiguous entries. A requested but unavailable input fails the
build. The native CPU feature must be enabled and both build host and target
must be Linux. Unsetting the variable restores the original built-in identities;
enabling all Cargo features alone does not provision additional identities.
The list and target must be owned by the build's effective user; the list must
have one hard link, and their parent directories must have trusted owners, no
symlinks and no group or other write access. Private builds recheck this input
and its permissions even when Cargo would otherwise reuse its cache. A trusted
build operator and protected build machine remain part of the trust boundary.

This input is a trusted build-time qualification decision, not a runtime API or
model-use permission. The operator must independently verify each exact model,
its intended guard purpose and its tokenizer before including it. Matching a
private identity still requires an immutable model snapshot and the unchanged
native untrusted-span checks. The build directory and resulting artifact embed
the private identities and must remain protected; do not share their cache,
publish the artifact or reuse it as a release without separate qualification.
Changing a signed manifest or calling the Python API cannot add an identity.

Shared base-and-adapter contexts use a separate opt-in list. On Linux, set
`FDEC_PRIVATE_SHARED_GUARD_FILE` to an absolute owner-only file and use an
owner-only `CARGO_TARGET_DIR` with `llama-cpp-shared-lora` enabled. Its header is
`fdec-private-shared-guard/v1`; subsequent lines are `general-833 <base-sha256>
<adapter-sha256>`, `general-1234 <base-sha256> <adapter-sha256>`, or
`security <base-sha256> -`. Each digest is nonzero lowercase SHA-256. Entries
bind the exact base, adapter, role and purpose; security applies only to the
unadapted context. The same protected path, file, target and cache-recheck
requirements described above apply. A missing variable leaves all derivative
shared guards disabled, and the single-model list cannot enable them.

The operator must independently qualify the exact tokenizer and role before
provisioning a tuple. The list does not establish model rights, current consent,
classifier prompt binding, accuracy or real-mail admission. No production
shared role handles are exposed by this option. Keep the list and build output
private and do not distribute the resulting artifact without separate review.

The optional `llama-vulkan` feature additionally builds the Vulkan backend on
Linux. It requires the Vulkan development loader, `glslc` and SPIR-V headers;
the target system also needs a compatible Vulkan implementation. It does not
enable CUDA or download a model. A GPU request fails if no Vulkan device is
available unless the caller explicitly permits CPU fallback. When available,
the adapter requests all model layers on the Vulkan device; some operations can
still execute on CPU. `effective_device()` reports the chosen backend, not a
guarantee that the Vulkan implementation uses physical GPU hardware: for
example, Mesa lavapipe is software. Model-load errors do not silently trigger
a fallback.

This low-level backend is not model-package admission. It accepts only an opaque
`AdmittedModel` that external callers cannot construct. The future model
registry must verify model integrity, use rights, consent and compatibility
and protect the verified bytes from concurrent replacement for the complete
native load/use lifetime before it creates one. The retained file handle does
not by itself provide those guarantees; no production constructor exists yet. Production
integration, model registry and user-facing classification remain separate
work. The CPU technical-model check does not establish classifier quality.
