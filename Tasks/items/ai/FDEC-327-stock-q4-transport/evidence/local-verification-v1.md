# FDEC-327 stock Q4_K_M transport verification

The candidate uses untouched stock Qwen3-0.6B safetensors at revision
`c1899de289a04d12100db370d81485cdf75e47ca`. The two independent
assemblies produced identical archive bytes. The local FDUpdate candidate
is 473,668,104 bytes, with 63,202,808 bytes of space below
the 536,870,912-byte cap.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `fdemailclassifier-model-linux-x86_64.tar.xz` | 473,668,104 | `190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df` |
| `qwen3-0.6b-stock-q4_k_m.gguf` | 484,220,256 | `e4833569e840868690f9be3fb35307eca919f3ca486a9995ea88ef1793bf4ee6` |

Claim source `10adce67b5c4a25ee3ae293691ac28094d450ecd`. The tested source tree before adding this evidence
and closure records is `c688538b1cdb93d42d88b2888b9d8c7bc7639bea`. The Bash recipe's canonical SHA-256
is `c2617758673c112041e8cb826c9bf710f290e679b6b56a3d2d536ae388e46b97`. Manual FDTasks 5.13 policy SHA-256
is `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`. The initial WSL preflight could not read the Windows
Git worktree pointer. Hashing inputs from the pinned Linux Git checkout
resolved this issue before either passing assembly began.

## AC-01. Exact inputs, archive integrity and limit

Run with the Bash recipe checked out as LF. In a Windows checkout that converts
shell scripts to CRLF, use the canonical Git blob in an isolated checkout with
LF enabled before running through WSL. The retained local inputs were used
read-only. Both invocations performed source verification and a full F16
conversion from the publisher snapshot before independent CPU quantization.

```bash
work=/root/.fdec327-owned
stock=/mnt/c/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter
scratch=/mnt/c/GitHub/FDEmailClassifier/training/outputs/fdec327-stock-q4-retry/scratch
previous=/root/.fdec324-owned
llama=/root/.fdec253-owned/llama-shallow
name=fdemailclassifier-model-linux-x86_64.tar.xz
for attempt in first repeat; do
    bash scripts/package/stock-model-q4.sh "$stock/stock" "$previous/README.md" \
        "$llama" "$stock/venv/Scripts/python.exe" "$scratch" "$previous/native" \
        "$work/$attempt/$name"
done
cmp -- "$work/first/$name" "$work/repeat/$name"
xz -t -- "$work/first/$name"
tar -xJf "$work/first/$name" -C "$work/extracted"
(cd -- "$work/extracted"; sha256sum --strict -c SHA256SUMS)
```

The existing verifier checked exact lengths and digests for all eight stock
files. The archive has the original publisher LICENSE and upstream card.
Their extracted bytes matched the original files. The archive carries NOTICE
with quantization attribution, PROVENANCE.txt and five verified checksums.
A separate directory with a one-byte-corrupted LICENSE was rejected
before conversion with `stock_model_snapshot_not_verified`. An occupied
output was rejected and its SHA-256 held. The same final guard that commits
the archive rejected a 536,870,913-byte sparse test file before linking.
It accepted the exact 536,870,912-byte boundary and an atomic no-clobber
test preserved an existing sentinel. The sparse files exercised the
publication size guard directly. The real archive passed XZ integrity,
byte comparison, a six-member inventory check, extraction and strict
payload checks. No external publisher was invoked.

Ubuntu 24.04 Linux x86_64 in WSL supplied the GNU tar 1.35 and XZ/liblzma 5.4.5
binaries. Bash pinned their executable digests. Compression used
`xz -T4 -0 --block-size=16MiB --check=crc64 --no-adjust --stdout`.
Offline Windows Python 3.14.5 loaded the existing wheel-locked CPU converter.
The converter was staged from clean llama.cpp revision
`29b52d398b294509746ec0a3f28948a3107c0213`. Both builds used standard Q4_K_M
with four quantizer threads and the same CPU build.

| Tool input | SHA-256 |
| --- | --- |
| Converter | `297502d115010e97b996e20dc9cdcfc90ee293df9b616259e5a646b64f410630` |
| CPU quantizer | `74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12` |
| CMake cache | `90171ac461b61ca6861d42af5355069ed4656975fd1e67a63235d2d458f66a29` |
| GNU tar | `c5040264a2663f3e0fe0963c4518d54e6292f1a84a7279144ac00ed1079d9df5` |
| XZ | `9e38d1c49a0817d6c73e49b912a99baf88b8880da472289b43d3e2adfb2b522e` |

## AC-02. Native offline CPU load

```bash
unshare --net env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$previous/native/bin/llama-completion" \
    -m "$work/extracted/qwen3-0.6b-stock-q4_k_m.gguf" -p '2 + 2 =' -n 2 -c 128 -t 2 -ngl 0 --temp 0 --seed 42 \
    --no-conversation --simple-io --no-display-prompt --no-warmup --ignore-eos --verbose
```

Exit zero. The pinned CPU completion binary, SHA-256
`1b06cdfd7f3bd9b0836b87a790be8a8d89782868f0870cb99f69d2b25456ceb3`, loaded GGUF V3 with a Qwen3 architecture, standard Q4_K - Medium, 311 tensors,
28 layers and 1,024 embeddings. It completed the invented two-token diagnostic. Output SHA-256 was
`9492eada59b3757693b51fefcf7fcc37789f66239f6f47cfa0e5c289658ed92f`. The verbose loader log SHA-256 was
`f8f8065d073ca138fc4e1405f8d9bbaafc4f3d23011ec84e26353178e5e3cfca`.

The local handoff package and adjacent checksum are in
`/root/.fdec327-owned/first/`. The repeat and extracted model are disposable and were
removed after extracting the integrity and native-load evidence. The bounded
local journal retains the commands, logs and exact hash inventory. FDEC-324
and the FDEC-093 dependency remain accepted as recorded. D011 stays Active.
D007 security and privacy, D008 qualification, signed admission, redistribution
rights, and release authorization remain separate. This verifies stock-model
transport and CPU operation only.
