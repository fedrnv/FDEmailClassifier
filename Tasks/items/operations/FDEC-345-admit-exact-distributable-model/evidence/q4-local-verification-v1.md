# FDEC-345 Q4_K_M local verification

The selected stock archive passed the local identity, inventory, provenance and
Linux x86_64 stock-package checks on 2026-12-22. The operator then separately
admitted the exact archive and approved public and commercial redistribution
under its applicable Apache-2.0 terms and bundled notices.

| Input | Exact identity |
| --- | --- |
| Published claim and test source | `ae422099c1491a1a8d052d6f35bbaef91c49d399` |
| Source tree | `369dd6fd06eecc4e2ac04dedf6780950aa139127` |
| FDTasks 5.13 policy SHA-256 | `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` |
| Repository rules SHA-256 | `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8` |
| Operator's local verification authority SHA-256 | `1b70e1729036cfb555afad4d784d9f2be328da4cc5d885b189cfaced699d29f9` |
| Local readiness SHA-256 | `014e135547fc815cc043cf877005b3491ec54e1f1630e769ce206c2a528eec23` |
| FDEC-327 package recipe SHA-256 | `c2617758673c112041e8cb826c9bf710f290e679b6b56a3d2d536ae388e46b97` |

## Current artifact identity

The regular file `fdemailclassifier-model-linux-x86_64.tar.xz` measured
**473,668,104 bytes** and SHA-256
`190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df`.
It matches FDEC-327 and D011 and fits FDUpdate's 536,870,912-byte per-artifact
ceiling with 63,202,808 bytes available. The issued SDK's target and approval
are outside this verification.

| Archive member | Bytes | SHA-256 |
| --- | ---: | --- |
| `LICENSE` | 11,343 | `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e` |
| `NOTICE` | 511 | `7bfdcf228698eaf293f1f69fcccae1955efa1b7f0937d8641d6cd744ab4d93d3` |
| `PROVENANCE.txt` | 1,001 | `b0b9488be9dc6c0c027b7adf3f54fd268b92387e96e28450021733bbc4a88b86` |
| `SHA256SUMS` | 408 | `89b71618012dc19985e0930b4b729e2a0c44bd21531f53a1241751cc5ec9e973` |
| `UPSTREAM-README.md` | 13,965 | `1ab64a26fcb3b461423b89a433a8c858f1bf8d4086f979cbb3ff878d47cf20e9` |
| `qwen3-0.6b-stock-q4_k_m.gguf` | 484,220,256 | `e4833569e840868690f9be3fb35307eca919f3ca486a9995ea88ef1793bf4ee6` |

The verifier used CPython 3.12.3 under WSL Ubuntu 24.04 in an elevated Windows
development session. It ran as `wsl.exe -d Ubuntu-24.04 -- python3 -B
<local-verifier> <retained-archive>`, using the ignored task-owned verifier
`local/fdec345-verify-q4.py` with SHA-256
`3647e49b2a358d150d1f49569c0e61fb0b633c02938898b2fd278806f63b8b48` and the
[FDEC-327 retained file](../../../ai/FDEC-327-stock-q4-transport/evidence/local-verification-v1.md).
The tool opened the input once without following its final symlink and hashed
the full file before opening the tar stream. It read only the six named regular
files, verified the XZ stream and all five payload checksums, and checked that
the input identity and timestamps remained stable. It read and parsed the GGUF
header and metadata without extracting any member to disk. The command exited
0. WSL emitted startup warnings before executing the verifier.

## License, notices and provenance

The packaged LICENSE and model card matched HTTP 200 responses for both text
files at the pinned Qwen/Qwen3-0.6B publisher revision
`c1899de289a04d12100db370d81485cdf75e47ca`. The card's Git blob is
`a50b19e76f5274f9ec99f5a5d99873dca5bff25e`. A separate read of the publisher's
pinned file-tree metadata found no upstream NOTICE file and confirmed the
1,503,300,328-byte safetensors Git LFS SHA-256
`f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
No publisher tensor or tokenizer payload was downloaded. The archive's exact
provenance and recorded FDEC-327 assembly bind the pinned stock snapshot and
tokenizer, conversion to F16 GGUF, Q4_K_M CPU quantization and pinned llama.cpp
revision `29b52d398b294509746ec0a3f28948a3107c0213`. The archive contains only
the GGUF and five supporting documents.

The publisher's Apache-2.0 terms permit commercial use and public distribution
of the stock work in object or modified form subject to the license conditions.
A redistributor includes the full license text, prominently identifies changes
in modified files, retains applicable attribution and notices, and respects
the license's limits on trademark permission. The unmodified publisher LICENSE
and card, Alibaba Cloud copyright attribution, and Qwen attribution are
present. Both NOTICE and the GGUF metadata explicitly identify the conversion
and quantization. The GGUF metadata also identifies the license and exact
publisher revision. The two approval flags in PROVENANCE.txt still describe
the original build, where distribution and production admission approval were
false. The later exact [admission](q4-exact-admission-v1.json) and
[redistribution](q4-exact-redistribution-v1.json) decisions bind the file
verified here and supersede those historical approval states for the scope of
FDEC-345.

[Publisher LICENSE](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/LICENSE),
[pinned publisher inventory](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca),
and [Apache License 2.0, sections 2–6](https://www.apache.org/licenses/LICENSE-2.0).

## Package compatibility and stop conditions

The archive is standard tar/XZ with a direct GGUF V3 member. Its GGUF declares
architecture `qwen3`, 311 tensors, numeric file type 15, and the Q4_K_M
description. FDEC-327 and D011 tested the same GGUF digest with the pinned
Linux x86_64 CPU llama.cpp build and an invented prompt. That exact-digest
compatibility result was reused without running a new inference load. The
current artifact fits the filename, platform and byte-sizing contract for a
separate FDUpdate stock model package. The current model staging and signed
manifest code require `model` kind, the protected exact model digest, matching
compatibility metadata and distinct admission and redistribution references.
No approved model target, signed release inputs or public URL were supplied or
exercised. The current SDK-v2 FDUpdate manifest governs the SDK alone.

The stock archive cannot serve as the trained FDFiles Inbox package. Its
inventory supplies no evaluated prompt or admitted trained provider, both
required by the FDE topic-only runtime. The FDEC-345 verification purpose is
the separate stock model package.

The local wrong-digest rerun replaced the expected archive SHA-256 with 64
zeroes and exited 1 before inspecting package members. FDEC-324's
543,424,688-byte archive remains ineligible, and D011's cap-plus-one rejection
remains applicable. FDEC-057's local synthetic model authorization rejection
also applies to the current guards. Comparing `Stage-Release.ps1` from its
accepted source `03fac957e18c6a25af4d00f636ba68a5eb676939` with the claim
source showed only a post-verification scratch cleanup flag change.

Both exact decisions identify the same filename, byte count and SHA-256 in
this evidence. FDEC-346 still requires separate qualification and authority
for its model version and target, reviewed release inputs and public issuance. The local verification produced no extracted weights, staged
bundle, signature or external release effect.

- [FDEC-327 verification and CPU load](../../../ai/FDEC-327-stock-q4-transport/evidence/local-verification-v1.md)
- [D011 independent review](../../../../epics/FDEC-EPIC-D011/reviews/R001/RESULT.md)
- [FDEC-057 accepted local review](../../../../epics/FDEC-EPIC-D008/reviews/R001/RESULT.md)
- [FDUpdate staging contract](../../../../../docs/release/fdupdate/README.md)
- [FDE topic-only runtime preparation](../../../../../crates/core/src/models/selected/topics.rs)
