# Stock Qwen3 CPU GGUF package v1

This local evaluation package contains the exact Qwen/Qwen3-0.6B stock
snapshot converted to GGUF with standard Q5_K_M quantization. The
source profile pins all eight publisher files by content and length.
The package preserves the publisher’s Apache-2.0 license and model card.
Its NOTICE and provenance identify the conversion and CPU quantization.
[Pinned Qwen source](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)

| Result | Bytes | SHA-256 |
| --- | ---: | --- |
| `stock-qwen3-0.6b-q5_k_m.tar.xz` | `534,023,348` | `9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb` |
| Unpacked `qwen3-0.6b-stock-q5_k_m.gguf` | 551,378,272 | `9f4fdff1ed341e750c9ff190d9b0c0f6a4352dd09d47df1c5d6822191226a7db` |

The archive is 2,847,564 bytes below the 536,870,912-byte FDUpdate per-artifact ceiling.
Admission and publication follow the separate D011 review and release
requirements.

## Build locally

Use an LF checkout for the Bash recipe. On Windows, an isolated worktree can
be created with `git -c core.autocrlf=false worktree add <path> <ref>`.

Use Ubuntu 24.04 x86_64 under WSL with the audited Windows Python 3.14.5
CPU-only wheel environment and a clean llama.cpp checkout at
`29b52d398b294509746ec0a3f28948a3107c0213`. The recipe verifies the stock
profile and model card, converter and wheel lock, the pinned `llama-quantize`
binary and CPU-only CMake configuration, and the native packaging tools.
The toolchain uses GNU tar 1.35, XZ Utils 5.4.5 with liblzma, and GNU C++
13.3.0. The unpacked `PROVENANCE.txt` records the tool digests.

The audited native build uses CMake 3.28.3 in Release mode with static
libraries, `GGML_CPU=ON`, `GGML_NATIVE=OFF`, dynamic backends disabled,
and GPU and RPC backends disabled. Reuse the audited native build with its
exact cache. The qualified cache SHA-256 is
`90171ac461b61ca6861d42af5355069ed4656975fd1e67a63235d2d458f66a29`.
The qualified `llama-quantize` SHA-256 is
`74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12`.

Use the exact published snapshot and publisher card. Point `WINDOWS_SCRATCH`
at an existing private, Git-ignored directory on the Windows volume. Create
the final archive and extraction directories under a private Linux
directory outside Git.

```bash
archive_dir=$(mktemp -d "${HOME}/stock-gguf.XXXXXXXX")
archive="$archive_dir/stock-qwen3-0.6b-q5_k_m.tar.xz"
bash scripts/package/stock-model.sh \
  "$STOCK_DIR" "$MODEL_CARD" "$LLAMA_CHECKOUT" "$WINDOWS_PYTHON" \
  "$WINDOWS_SCRATCH" "$NATIVE_BUILD" "$archive"
```

`STOCK_DIR` is the snapshot on the Windows volume. `MODEL_CARD` is the exact
13,965-byte publisher README with Git blob
`a50b19e76f5274f9ec99f5a5d99873dca5bff25e`. `WINDOWS_PYTHON` is the
audited virtual environment’s `python.exe`. `NATIVE_BUILD` contains
`CMakeCache.txt` and `bin/llama-quantize` from the pinned CPU-only build.
The pinned publisher LICENSE SHA-256 is
`832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`.

The recipe checks the exact GGUF size and digest after quantization. It
publishes the archive only after compression and the size check succeed.
An occupied output path is rejected.

## Unpack and verify

Run the recipe’s unpack mode with the archive SHA-256 from the table and
a new destination under your private archive directory.

```bash
bash scripts/package/stock-model.sh --unpack "$archive" \
  9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb \
  "$archive_dir/unpacked"
(cd "$archive_dir/unpacked" && sha256sum --strict -c SHA256SUMS)
```

The outer archive is a GNU tar in a standard XZ stream with CRC64. Its
model member ends in `.gguf.fdl1` and begins with `FDL1`. The storage layout
transposes byte lanes in groups of up to 16,384 blocks within each Q5_K or
Q6_K tensor. The unpack command reverses the transposition, restores the
GGUF magic and verifies the exact GGUF SHA-256 and payload checksums before
publishing the directory. Use the resulting `.gguf` with llama.cpp.

The unpack command bounds the compressed input, expanded tar and individual
members. It limits XZ decoder memory, checks member names and types, and stages
the verified files privately. It rejects
unexpected members, links and occupied output paths.

The local acceptance check builds the stock package twice from the same
pinned inputs, compares both archives and both unpacked models, and loads
one unpacked model with the pinned CPU runtime. The CPU check uses only an
invented technical prompt.
