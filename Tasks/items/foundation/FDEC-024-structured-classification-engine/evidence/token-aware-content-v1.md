# FDEC-024 token-aware content guard: development evidence

Base revision: `5e1d0387818c868552721628ba541d63b94ebca9`.
Scope and execution readiness are recorded in the accompanying task events.
This is software development evidence, not model-use admission or release approval.

The selected evaluated routes preserve canonical email text and fail closed unless
the protected model identity, role, runtime vocabulary and special-token sequence
match the supported configuration. The guard checks the complete serialized input,
including tokens crossing the untrusted span. Unknown models and the default custom
backend guard fail closed. Custom `Model` implementations are trusted code. This
does not prevent semantic prompt injection or establish model rights or quality.

Local checks use only synthetic inputs and a random-weight Qwen technical fixture,
SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
the native backend uses pinned llama.cpp revision
`29b52d398b294509746ec0a3f28948a3107c0213`. The real model and real mail were
not used. The fixture is permitted by the guard only in Rust test builds.

- Windows: classifier unit tests, 22 passed; selected-runtime synthetic tests,
  10 passed; default and `llama-cpp` feature clippy passed with warnings denied.
- Linux and Windows: native guard test on the protected technical fixture passed;
  it covers the 27 loaded special markers in both fields and routes, unchanged
  safe text, malformed ranges, cancellation, and rejection of an unprotected file.
- Linux and Windows: exact model-role digest tests passed.
- An independent agent reviewed the guard's identity binding, roles, loaded
  vocabulary, span boundaries and UTF-8. Its test recommendations were included.

The guard scans the vocabulary and retokenizes requests; Linux additionally hashes
the sealed model at load. Pilot latency and startup cost have not been measured on
the admitted models. Prior rights, current authority, selected-bundle admission,
real-data approval, quality qualification and FDFiles integration remain open.
