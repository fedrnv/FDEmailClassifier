#!/usr/bin/env python3
"""Expand a public random technical LoRA adapter for a 1,024-wide fixture."""
import hashlib
import os
import sys
from pathlib import Path

import gguf
import numpy as np

source = Path(sys.argv[1])
destination = Path(sys.argv[2])
expected = {
    "17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3",
    "ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45",
}
with source.open("rb") as file:
    if hashlib.file_digest(file, "sha256").hexdigest() not in expected:
        raise SystemExit("unexpected technical adapter")
if destination.exists() or destination.is_symlink():
    raise SystemExit("refusing to overwrite an existing destination")
if os.stat(destination.parent).st_mode & 0o077:
    raise SystemExit("destination directory must be owner-only")
reader = gguf.GGUFReader(source)
writer = gguf.GGUFWriter(destination, "qwen3")
for name, field in reader.fields.items():
    if name.startswith("GGUF.") or name == "general.architecture":
        continue
    subtype = field.types[1] if len(field.types) > 1 else None
    writer.add_key_value(name, field.contents(), field.types[0], subtype)
for tensor in reader.tensors:
    if tensor.name.endswith(".lora_a") and tensor.data.shape == (2, 32):
        expanded = np.tile(tensor.data, (1, 32))
    elif tensor.name.endswith(".lora_b") and tensor.data.shape == (32, 2):
        expanded = np.tile(tensor.data, (32, 1))
    else:
        raise SystemExit("unexpected adapter tensor")
    writer.add_tensor(tensor.name, expanded, raw_dtype=tensor.tensor_type)
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()
with destination.open("rb") as file:
    print("synthetic adapter sha256:", hashlib.file_digest(file, "sha256").hexdigest())
