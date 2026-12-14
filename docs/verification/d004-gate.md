# D004 targeted Rust inference gate

Run locally on Linux x86-64 CPU from the frozen source tree with the workspace
Rust toolchain, lockfile, an offline Cargo cache and the clean pinned
llama.cpp source configured through `FDEC_LLAMA_CPP_DIR`.

```sh
python3 scripts/verification/d004.py . /path/to/technical.gguf
```

The runner accepts only the 125,024-byte seed-253 random-weight fixture
identified by SHA-256 in the script and in the published FDEC-022 and FDEC-253
verification. Keep its file and the reusable build inputs outside Git.
When reusing an extracted source directory, compare its functional inputs
byte for byte with the frozen candidate before execution.

AC-01 covers MIME and field preprocessing, versioned advisory classification,
CPU model loads and sealed descriptors, bounded worker execution, and the
registry-to-native activation handoff. AC-02 covers malformed and over-limit
inputs, invalid or mismatched artifacts, failed replacement with the original
model still usable, prompt-boundary rejection, cancellation and queue and
snapshot limits. An exact native selector must run one test successfully. A
focused selector must run at least one test successfully.

The local evidence records the runner's process exit and each selector's
result. Test input is synthetic. The gate covers portable CPU software
behavior and grants no model admission, mailbox or publication authority.
