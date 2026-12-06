#!/usr/bin/env python3
"""Expand a public random technical Q8 fixture to the 1,024-feature width.

This tiles artificial weights; it is not a trained or useful classifier.
Run only in an owner-private disposable directory with numpy and gguf-py.
"""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import gguf

source = Path(sys.argv[1])
destination = Path(sys.argv[2])
expected = "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330"
with source.open("rb") as file:
    if hashlib.file_digest(file, "sha256").hexdigest() != expected:
        raise SystemExit("unexpected technical fixture")
if destination.exists() or destination.is_symlink():
    raise SystemExit("refusing to overwrite an existing destination")
if os.stat(destination.parent).st_mode & 0o077:
    raise SystemExit("destination directory must be owner-only")

reader = gguf.GGUFReader(source)
writer = gguf.GGUFWriter(destination, "qwen3", use_temp_file=True)
scaled = {
    "qwen3.embedding_length",
    "qwen3.feed_forward_length",
    "qwen3.attention.key_length",
    "qwen3.attention.value_length",
}
for name, field in reader.fields.items():
    if name.startswith("GGUF.") or name == "general.architecture":
        continue
    value = field.contents()
    if name in scaled:
        value *= 32
    subtype = field.types[1] if len(field.types) > 1 else None
    writer.add_key_value(name, value, field.types[0], subtype)
for tensor in reader.tensors:
    data = tensor.data
    if data.ndim == 1:
        expanded = np.tile(data, 32)
    elif tensor.name == "token_embd.weight":
        expanded = np.tile(data, (1, 32))
    else:
        expanded = np.tile(data, (32, 32))
    writer.add_tensor(tensor.name, expanded, raw_dtype=tensor.tensor_type)
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()
with destination.open("rb") as file:
    print("synthetic fixture sha256:", hashlib.file_digest(file, "sha256").hexdigest())
