# FDEC-324 stock Qwen3 CPU package checkpoint

The exact Q5_K_M GGUF was built twice and passed the isolated Linux CPU runtime
check. The smallest completed transport tested was 543,424,688 bytes as XZ.
That exceeds FDUpdate's 536,870,912-byte per-artifact ceiling by 6,553,776
bytes. AC-01 remains incomplete at the size criterion. AC-02 passed.

Claim source `747cfd4f0a53b07bae3a6153b09cf366db065692`. Manual FDTasks 5.13
policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The original implementation draft is frozen as [stock-package-recipe-v1.sh](stock-package-recipe-v1.sh)
with SHA-256 `2ae878c71821138652fcaff7f0374ada6373e2f4de1b9257859d5b2b7e88350a`. Its gzip size guard rejected both assemblies.

## Input and local conversion

The verifier checked all eight exact files in `training/baseline/qwen-stock-v1.json`
against their lengths and digest algorithms. Qwen/Qwen3-0.6B safetensors at
`c1899de289a04d12100db370d81485cdf75e47ca` measured 1,503,300,328 bytes with
SHA-256 `f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
The pinned Apache-2.0 LICENSE SHA-256 was
`832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`.
The separately checked 13,965-byte model card had Git blob
`a50b19e76f5274f9ec99f5a5d99873dca5bff25e`. The pinned tree has no separate
NOTICE. The package carries the original license and card and records
conversion, quantization and attribution in the NOTICE and GGUF metadata.
[Pinned publisher tree](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)

The assembly used clean llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`
with pinned converter SHA-256
`297502d115010e97b996e20dc9cdcfc90ee293df9b616259e5a646b64f410630`.
The Windows Python 3.14.5 converter ran from the repository's existing
SHA-256-pinned wheel lock under PyTorch 2.15.0+cpu. The recipe used local
snapshot paths and offline Hub settings. It staged pinned converter sources
and data on NTFS and streamed the complete F16 intermediate to WSL in binary
mode. A 64 MiB slice matched the source byte-for-byte in an interop check.

Linux quantization used Ubuntu 24.04 x86_64 in WSL, CMake 3.28.3 and GNU C++
13.3.0 without GPU backends. The quantizer SHA-256 was
`74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12`.
The CPU completion binary SHA-256 was
`1b06cdfd7f3bd9b0836b87a790be8a8d89782868f0870cb99f69d2b25456ceb3`.
The CMake-cache SHA-256 was
`90171ac461b61ca6861d42af5355069ed4656975fd1e67a63235d2d458f66a29`.
Both assemblies used standard Q5_K_M quantization with one thread and the
same pinned inputs in separate scratch directories.

## AC-01. Verified contents and size blocker

The two uncompressed tars matched byte for byte with `cmp`. Extraction and
`sha256sum --strict -c SHA256SUMS` passed for all five contents. The
corrupted-LICENSE fixture was rejected before conversion and produced no
archive. The occupied-output sentinel was rejected and its SHA-256 held.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| Stock Q5_K_M GGUF | 551,378,272 | `9f4fdff1ed341e750c9ff190d9b0c0f6a4352dd09d47df1c5d6822191226a7db` |
| Uncompressed tar | 551,413,760 | `1b217997d6bd234e5093d4309c01cd05ffba498c16e73b3fbcb765f6562834f9` |
| XZ technical archive | 543,424,688 | `d9d6b0f0ab8942c5c8dffdabcc58c8738b59e75bfb8305c715f11f3e474e296e` |

Uncompressed packaging overhead was 35,488 bytes. FDUpdate's committed
release schema and hawkBit deployment template agree on the 536,870,912-byte
limit. The gzip pass reached at least 543,517,597 bytes and its guard
rejected the output. The original source and previously existing files were
preserved.
[FDUpdate release schema](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/crates/fdupdate-contract/schemas/fdupdate-release-v1.schema.json)
[FDUpdate deployment template](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/server/deploy/fdupdate-server)

The two exact unchanged tar inputs were compressed using
`xz -T4 -6 --check=crc64 --stdout`. XZ and liblzma reported 5.4.5 from the
installed Ubuntu packages `5.6.1+really5.4.5-1ubuntu0.4`, which passed
`dpkg -V`. The XZ executable SHA-256 was
`9e38d1c49a0817d6c73e49b912a99baf88b8880da472289b43d3e2adfb2b522e`.
The independent repeat matched the same size and SHA-256.
The retained XZ decoded byte-for-byte to the checked uncompressed tar.
The adjacent checksum was re-read with `sha256sum --strict -c`.

## AC-02. Native CPU load

```bash
work=/root/.fdec324-owned
unshare --net env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$work/native/bin/llama-completion" \
  -m "$work/extracted/qwen3-0.6b-stock-q5_k_m.gguf" -p '2 + 2 =' -n 2 \
  -c 128 -t 2 -ngl 0 --temp 0 --seed 42 --no-conversation --simple-io \
  --no-display-prompt --no-warmup --ignore-eos --verbose
```

The command exited zero. The loader reported GGUF V3, `qwen3`,
`Q5_K - Medium`, 311 tensors, 28 layers, 1,024 embeddings, 751.63M parameters
and a 520.16 MiB CPU-mapped tensor buffer. The embedded license was Apache-2.0.
The runtime overrode the type of one control-looking stock tokenizer token.
The invented input completed as a technical load and generation diagnostic.
The captured output SHA-256 was
`9492eada59b3757693b51fefcf7fcc37789f66239f6f47cfa0e5c289658ed92f`
and the verbose log SHA-256 was
`b20aa127b890d6f463fef23c2efb3ef4cccbf524b6a309709ee65f0f87e31372`.

## Retained evidence and restart condition

The retained local technical archive and sidecar are
`/root/.fdec324-owned/qwen3-0.6b-stock-q5_k_m-technical-size-rejected.tar.xz`
and the adjacent `.sha256`. Technical logs and reusable exact inputs remain
local. A qualifying successor for this task must keep the standard Q5_K_M
GGUF identity, deliver an eligible lossless package at or below 536,870,912
bytes, and verify that package. Signed admission, classifier quality,
independent redistribution review and FDUpdate publication remain separate.
