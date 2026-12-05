# FDEC-267: private Q8/Q4 candidate preparation

## Result and limits

On 2026-12-05, six private GGUF candidates were created on the authorized
project VPS from the three exact selected inputs, without pruning, an
importance matrix, real mail or historical data. Both original providers and
the base encoder were hashed before and after; their bytes did not change.
Candidate weights remain root-protected outside Git. Their new hashes are
candidate identities, not signed model admission or permission to distribute.

| Component | Original bytes | Q8_0 bytes | Q4_K_M bytes |
| --- | ---: | ---: | ---: |
| Provider 833 | 1,198,182,240 | 639,446,880 | 396,704,608 |
| Provider 1234 | 1,198,182,240 | 639,446,880 | 396,704,608 |
| Base encoder | 1,509,347,328 | 804,753,408 | 484,219,904 |
| **Total** | **3,905,711,808** | **2,083,647,168** | **1,277,629,120** |

The file totals are approximately 3.64, 1.94 and 1.19 GiB, reductions of
46.65% and 67.29% from the originals. They do **not** measure the full
classifier's runtime RAM, memory-mapped pages, contexts, protected copies,
speed, accuracy or ability to run on a 4 GiB server.

## Identity and technical checks

The tool was built from exact llama.cpp commit
`29b52d398b294509746ec0a3f28948a3107c0213`. The checked-in source verifier
checked all 4,607 tracked files against that tree, rejected hidden index flags
and unexpected ignored files, and used a restricted Git environment before
and after the isolated CPU build. The v2 quantizer binary SHA-256 was
`802f664aad55a12582d6d3796b7a1611bed79fe63513b2f551d5c1eb88b74fcc`;
its six project shared libraries were individually pinned in the checked-in
conversion script. System libraries and the host administrator remain part
of the trust boundary.

The `fdec267-quantize-main-20261205` unit was launched with a 6 GiB memory maximum, no swap,
two CPU quota, 64-task maximum, private network namespace, `AF_ALG`-only
address families, strict filesystem protection, a single task-owned writable
directory and a 3,600-second limit. The harness independently checked its
cgroup, network namespace, socket denial, inherited socket absence, file
permissions, input and tool hashes, and available disk before transformation. The transient unit was collected, so the complete launch settings cannot be independently recovered from its journal.
The six commands used `llama-quantize <input> <output> <Q8_0|Q4_K_M> 2`;
no pruning, calibration-data or importance-matrix option was passed. The unit
exited 0 in 53.123 seconds; its cgroup peak was 4,265,070,592 bytes, with zero
recorded OOM events. That is a **conversion** peak, not inference memory.
Protected aggregate SHA-256:
`0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e`.

The separately bounded GGUF inspection read and hashed each candidate and its
original and compared architecture, tokenizer metadata, architecture-specific
configuration, tensor names, shapes and counts. All six matched their own
originals in those properties and reported the intended quantized file and
tensor types. This does not compare every GGUF metadata field or prove
numerical equivalence. Protected inspection aggregate SHA-256:
`ea0c18e764c5aeaef75416aaf84ff7f0ea57ab61c67b8b0d69af69744f65561f`.

Before conversion, an initial preflight stopped without touching weights
because the pinned tool uses exit code 1 for its valid help text. The revised
preflight checked both its expected usage and supported formats and passed;
the actual conversion used this changed candidate. Independent review also
identified source-verification and network-isolation gaps before conversion;
the verifier, rebuilt tool, socket restrictions and protected working
directory were strengthened before the successful run.

The owner requested support for any one through three model roles and further
optimizations, explicitly excluding pruning, before integration. Actual CPU
inference measurements, numerical/quality evaluation, selectable configurations,
other optimizations, authority, real-mail use and FDFiles integration are
still open. A passing synthetic inference check cannot establish general
quality; do not carry the original model's historical metrics over to the new
quantized candidates.
