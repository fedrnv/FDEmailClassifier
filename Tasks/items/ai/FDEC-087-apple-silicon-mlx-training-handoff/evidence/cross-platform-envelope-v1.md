# Cross-platform return-envelope inspection

On the original Windows workstation, Ubuntu 24.04 WSL and Python 3.12.3 ran `python -m unittest discover -s training/finetune/mlx_tests -p test_receiver.py -v` (4 passed) and the existing `test_handoff.py` suite (13 passed). The new synthetic checks cover a platform mismatch, modified artifact, unexpected file, modified return receipt, changed owner confirmation and changed producer checkout. The original full verifier still rejects a different signed origin.

The new inspection command was then run on the private received return with the exact clean producer checkout and the existing protected owner confirmation. It authenticated nine listed artifacts, handoff SHA-256 `7b2190fd72ddb981a5a1f2f3717aeba15122badaa707a3ac7e1d9c4c84550148` and return-manifest SHA-256 `18d228b1b5c1e3ad42c310b85f3b20af808faf6752c1e55a329fba66f24a0bcb`. The result explicitly reports no training-return completion, no model runtime verification and no public weight permission.

This is an envelope inspection only: it does not admit current data, authenticate the numerical checkpoint, qualify the CPU model runtime, compare logits, convert GGUF, or execute end-to-end acceptance. Those checks remain open, including a separately qualified receiving path for the signed cross-platform handoff. CUDA testing is excluded from version 1.0 by owner decision.
