# FDEC-304 initial technical attempt

The initial isolated CPU baseline build and Q8-cache build completed using the
same protected source candidate, shared-LoRA, AVX2 and 512-token physical
microbatch. The baseline random 32-wide Qwen fixture completed the causal,
noncausal, repeated-output, security-feature and boundary test. Its maximum
absolute feature deviation from the existing technical F16 reference was below
0.000001 for the reported 512, 513, 600 and 700 token inputs.

The Q8 test returned `InvalidModel` while opening the same small technical
fixture and did not execute its input. The original test incorrectly expected
the fixture to support Q8 cache. Inspection of its public random GGUF metadata
found 8-element K and V attention heads, whereas the pinned backend's Q8_0
cache and enabled Flash Attention require the head dimensions to be divisible
by the 32-element quantization block. This is a fail-closed rejection, not a
successful Q8 test or a model-quality finding. The failed case, its terminal
state, logs and original source/build artifacts remain on the authorized VPS;
the failed unit was reconciled and stopped.

The revised candidate separately tests that this incompatible fixture rejects,
and uses an independently hash-checked random 1024-wide Qwen fixture with
256-element heads and technical adapters for positive Q8 execution. Its
noncausal variant is created from the same random weights by adding only the
causal-attention metadata and preserving tensor bytes. The two MLA dimension
fields are also checked directly before CPU Q8 context construction and before
test inspection, avoiding a pinned upstream assertion on a partially set pair.
That check occurs after model loading and is not a general guarantee for
arbitrarily malformed GGUF files. The revised tests are separate from the
retained failure; no selected model or real mail has been used.
