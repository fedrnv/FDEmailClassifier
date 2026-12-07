# FDEC-315 diagnostic wheel inspection and installation

Both private diagnostic wheels passed a content check for their CPython 3.13
Linux tag, ZIP integrity, a unique native extension, the typing marker and
the required static diagnostic markers. The selected guard's three identity
strings appeared in the qualified extension and were absent from the default
extension; three named synthetic Python export markers were absent from both.
The saved CMake caches reported shared LoRA, AVX2 and the small physical
microbatch enabled; shared test counters, Q8 K/V, CUDA, Metal and Vulkan were
disabled. Synthetic tests checked positive and negative wheel-content cases.
String presence and CMake configuration are not, alone, proof of role guard
behavior or of executed native kernels.

The isolated offline install unit `fdec315-diagnostic-install-v1`, invocation
`52b4d1f74418435bbf2d5ee386b5e633`, completed with `Result=success`,
`ExecMainStatus=0` and peak memory 125,173,760 bytes. The two wheels were
installed into separate new Python 3.13 environments. A checker run with
`python -I -B` verified each environment and module origin, installed wrapper
and extension equality with its inspected wheel, the quantized entry point and
absence of three named synthetic Python exports. Both passed without loading
model weights.

Runtime controls, authenticated trace and case records, and exact selected
role outcomes are still pending. These wheels are diagnostic and private; they
are neither release packages nor evidence of permission for real mail.
