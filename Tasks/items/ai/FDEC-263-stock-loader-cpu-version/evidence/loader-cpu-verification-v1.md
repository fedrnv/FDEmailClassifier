# Stock loader CPU distribution version verification

Execution baseline: published claim `c6883fe`. The loader accepts the exact
profile package pins and, for PyTorch alone, the exact pinned version with a
`+cpu` local suffix. For a `+cpu` distribution it rejects reported CUDA or HIP
build metadata before opening the tokenizer or model. Runtime identity records
the actual installed distribution versions instead of the profile values.
The original exact version remains accepted; snapshot verification, offline
loading, CPU placement and the existing admission guards remain in place.

## Focused software checks

`python -m unittest discover -s training/baseline/tests -p test_baseline.py -k CoreTests`
passed all nine tests on Windows Python 3.13.17. The new focused test exercises
both accepted versions, records the actual version, and rejects altered upstream
versions, GPU or extra local suffixes, a mismatched transformers pin, and CPU
labels with CUDA or HIP build metadata. Invalid cases never invoke the tokenizer
or model loader. `git diff --check` passed.

## Actual stock CPU load

The authorized local Ubuntu WSL environment loaded the pinned public stock Qwen
snapshot offline through the modified `LocalQwen`, which verified all snapshot
files before and after loading. The only input was the fixed synthetic text
`Synthetic verification input.` No trained project model or private mail was
used. With `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, one CPU thread and
Python `-B`, a forward pass reported `torch=2.15.0+cpu`,
`transformers=5.23.0`, device `cpu`, five tokens, logits shape
`[1, 5, 151936]`, and all finite values. The timed command exited zero.
No CUDA or HIP execution occurred. This is a loader and forward-pass check,
not trained-model admission, classification quality, FDFiles integration,
permission to use real mail or release.

The first invocation produced the same successful model output but its shell
here-document had a CRLF terminator and caused a Python `NameError` after the
output. It was repeated with a standalone LF Python script and exited zero.

A broad Windows test attempt initially lacked `pyarrow`. An attempt under WSL
ran the focused tests but the three separate D002 rights-fixture tests failed
when Linux invoked the Windows PowerShell rights guard with Linux paths. A
further Windows run using the repository-pinned, hash-verified `pyarrow`
26.0.1 in an isolated target is still running at this evidence checkpoint;
its final outcome must be recorded separately before relying on it.

Normalized source SHA-256 values at verification:

- `training/baseline/local_model.py`: `9abd68c2acd553f83a2214038223731b3a8b420097ebb10971bb337dfeade20c`
- `training/baseline/tests/test_baseline.py`: `99c39a403d0c812022a890cf11b36b35673f45fc88219d302ab147a5f276a7cd`

Stock safetensors SHA-256:
`f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
The stock profile binds every snapshot file. No model weights or input vectors
were added to Git.
