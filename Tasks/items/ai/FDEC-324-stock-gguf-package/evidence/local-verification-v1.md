# FDEC-324 local verification

FDEC-324 passed both acceptance criteria for the local exact-stock CPU
package. The published implementation base is
`98db2785bcdcdabe1888bf6f7d1b0a5169b58ef2`. The canonical readiness
binding resolves to SHA-256
`0463d55c5f8b8d69185e4d63d85fa60ba934b5a66e2c6b4992a3937a6ae849e2`.
Manual FDTasks 5.13 policy is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.

## AC-01. Exact inputs and reproducible archive

Both independent runs used the stock profile pinned at baseline
`1e2f78a9559542234cc48d499b9cdde85233b023` and all eight files of
Qwen/Qwen3-0.6B at
`c1899de289a04d12100db370d81485cdf75e47ca`. The Windows verifier checked
the pinned byte lengths and digests before each conversion. The safetensors
was 1,503,300,328 bytes with SHA-256
`f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
The 13,965-byte upstream model card had Git blob
`a50b19e76f5274f9ec99f5a5d99873dca5bff25e` and the publisher LICENSE had
SHA-256 `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`.
The package manifest, original Apache-2.0 text and card, NOTICE and
provenance passed checksum verification after extraction.

Each run used a separate private scratch directory. The pinned Windows
Python 3.14.5 CPU wheel environment used the audited lock and PyTorch
2.15.0+cpu. The offline converter produced F16 from the local snapshot.
The pinned Linux x86_64 llama.cpp CPU quantizer produced Q5_K_M with
one thread. GPU backends were disabled in the pinned CMake build.

| Tool or pinned input | SHA-256 or revision |
| --- | --- |
| llama.cpp checkout | `29b52d398b294509746ec0a3f28948a3107c0213` |
| `convert_hf_to_gguf.py` | `297502d115010e97b996e20dc9cdcfc90ee293df9b616259e5a646b64f410630` |
| `llama-quantize` | `74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12` |
| `llama-completion` | `1b06cdfd7f3bd9b0836b87a790be8a8d89782868f0870cb99f69d2b25456ceb3` |
| Native CMake cache | `90171ac461b61ca6861d42af5355069ed4656975fd1e67a63235d2d458f66a29` |
| GNU tar 1.35 | `c5040264a2663f3e0fe0963c4518d54e6292f1a84a7279144ac00ed1079d9df5` |
| XZ Utils 5.4.5 | `9e38d1c49a0817d6c73e49b912a99baf88b8880da472289b43d3e2adfb2b522e` |
| liblzma | `26b37d25f7ca2a2d348de8ecabacda12e921cd933b21fa069a179760db77219d` |
| GNU C++ 13.3.0 | `ad9c7cecc1abde5f9da20189dad25b53bf0ff1c6abd7cfed5545455bbd7b1fc7` |

```bash
repo=/mnt/c/w/fdec324-stock-recovery-q5
held=/root/.fdec324-owned
windows=/mnt/c/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter
qualified=/root/.fdec324-recovery.tBiZBz8E/qualified
archive_sha=9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb
for run in a b; do
    bash "$repo/scripts/package/stock-model.sh" "$windows/stock" \
        "$held/README.md" /root/.fdec253-owned/llama-shallow \
        "$windows/venv/Scripts/python.exe" "$windows/scratch" "$held/native" \
        "$qualified/$run/stock-qwen3-0.6b-q5_k_m.tar.xz"
    bash "$repo/scripts/package/stock-model.sh" --unpack \
        "$qualified/$run/stock-qwen3-0.6b-q5_k_m.tar.xz" "$archive_sha" \
        "$qualified/final-check/$run/extracted"
    (cd -- "$qualified/final-check/$run/extracted" && sha256sum --strict -c SHA256SUMS)
done
cmp -- "$qualified/a/stock-qwen3-0.6b-q5_k_m.tar.xz" \
    "$qualified/b/stock-qwen3-0.6b-q5_k_m.tar.xz"
cmp -- "$qualified/final-check/a/extracted/qwen3-0.6b-stock-q5_k_m.gguf" \
    "$qualified/final-check/b/extracted/qwen3-0.6b-stock-q5_k_m.gguf"
```

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Both final archives | 534,023,348 | `9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb` |
| Both reconstructed GGUFs | 551,378,272 | `9f4fdff1ed341e750c9ff190d9b0c0f6a4352dd09d47df1c5d6822191226a7db` |

The result is 2,847,564 bytes below the 536,870,912-byte cap.
Both archive files and both reconstructed models matched byte for byte.
The recipe stores a reversible byte-lane transform in a standard CRC64 XZ
stream. Its unpack mode reconstructs the original GGUF, verifies its exact
size and SHA-256, and checks all six allowed regular archive members and the
five decoded payload checksums before publishing the directory.

The preconversion corruption fixture appended bytes to a private LICENSE
copy while using the other seven exact publisher files. The snapshot verifier
returned `stock_model_snapshot_not_verified` and no archive appeared.
An occupied archive path retained its sentinel. The shared publication guard
rejected the 543,430,588-byte direct XZ test without creating a result.
The final unpack mode rejected a wrong digest, invalid XZ, a symlink
member, an oversized member and an occupied directory. The occupied
directory’s sentinel held. Rejections for fresh destinations created no
output directory. The final installed recipe accepted an exact-cap sparse
size fixture at the publication guard and rejected cap plus one byte at
both publication and unpack. It also rejected an archive digest mismatch.

Build A started at 16:29:31Z and build B at 16:41:47Z on 2026-12-14.
The two builds used recipe SHA-256
`5e4a954db054dcfa401cec1ab20a5eeaea59f8f7da7257f37a28ee1b918694ef`.
The subsequent candidate changes were confined to the unpack function.
The byte-identical staged and installed final recipe had SHA-256
`da02e7e95b35174633771f2a7798c3785a1e329f69ae2897306b149fd7aaed61`.
The final checks repeated both exact extractions and the unpack negatives
with the bounded compressed input, member listing and member extraction.
After the successful CPU run, a disposable check harness encountered a
quoting error while reading later shape assertions. The corrected follow-up
checked the remaining shape lines from the captured log and completed
bounded extraction and checksum verification for the second archive.

## AC-02. Separate Linux CPU load

```bash
unshare --net env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    "$held/native/bin/llama-completion" \
    -m "$qualified/final-check/a/extracted/qwen3-0.6b-stock-q5_k_m.gguf" \
    -p '2 + 2 =' -n 2 -c 128 -t 2 -ngl 0 --temp 0 --seed 42 \
    --no-conversation --simple-io --no-display-prompt --no-warmup \
    --ignore-eos --verbose
```

The exact pinned CPU completion binary exited zero and reported GGUF V3,
`qwen3`, Q5_K Medium, 311 tensors, 28 layers, 1,024 embeddings, 751.63 million
parameters and 520.16 MiB
for the quantized tensor data. The arithmetic prompt is a fixed synthetic
technical load diagnostic. D011’s admission, release and independent review
requirements govern any later use beyond local evaluation.

| Retained verification log | SHA-256 |
| --- | --- |
| Full build A | `255793b54528d0016b61ad31968d1578c06f0122ccbb41d8514b5deda711f5e0` |
| Full build B | `0c9f0ac2763feb8ac8cf8619efecd998c658738547a3c4ef40e8eb644f9d0ee5` |
| Native diagnostic stdout | `9492eada59b3757693b51fefcf7fcc37789f66239f6f47cfa0e5c289658ed92f` |
| Native diagnostic verbose log | `66f319a30e20bc7995f1df2f3bca2bcd6d289cc043876b3b924d25d184238fec` |

## Local handoff and cleanup

The verified archive and its sibling SHA-256 sidecar are retained in
`/root/.fdec324-recovery.tBiZBz8E/qualified/a/`. The verified unpacked model is
in `qualified/final-check/a/extracted/` within that private recovery directory.
The exact source, audited tools, prior technical archive, successful
feasibility archive and verification logs were retained. Removed obsolete
owned transport experiments, duplicate archives and extracted models,
and disposable fixtures. After cleanup the retained sidecar rechecked the
archive successfully. The sidecar itself has SHA-256
`32bb2c56668bdac3ab4b76e7b8f179e5dce4c21cbbb137685f23807bfb000ec5`.
