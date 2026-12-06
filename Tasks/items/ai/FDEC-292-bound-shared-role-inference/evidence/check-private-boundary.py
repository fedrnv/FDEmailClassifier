#!/usr/bin/env python3
"""Compile independent sibling-module attacks against a disposable source copy."""
import hashlib
import os
import subprocess
from pathlib import Path

root = Path(os.environ["FDEC292_ROOT"])
source = root / "source/crates/core/src/models/selected/manifest/shared/quantized.rs"
original = source.read_bytes()
before = hashlib.sha256(original).hexdigest()
probes = [
    ("forge_prompt", "E0451", """
fn probe(p: crate::classifier::EvaluatedPrompt) -> BoundGeneralPrompt {
    BoundGeneralPrompt { role: 0, prompt: p }
}
"""),
    ("extract_inputs", "E0624", """
fn probe(p: &mut QuantizedPrepared) { let _ = p.native_inputs(); }
"""),
    ("extract_group", "E0616", """
fn probe(s: &mut QuantizedNativeSession<'_>) { let _ = &mut s.group; }
"""),
    ("swap_prompts", "E0616", """
fn probe(s: &mut QuantizedNativeSession<'_>) { s.prompts.swap(0, 1); }
"""),
]
command = ["cargo", "check", "--offline", "--locked", "--release", "-p",
           "fdemailclassifier-core", "--features",
           "llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures"]
try:
    for name, error, code in probes:
        source.write_bytes(original + b"\n#[allow(dead_code)]\n" + code.encode())
        result = subprocess.run(command, cwd=root / "source", capture_output=True, text=True)
        (root / ("compile-" + name + ".log")).write_text(result.stdout + result.stderr)
        if result.returncode == 0 or f"error[{error}]" not in result.stderr:
            raise SystemExit(f"unexpected compile result: {name}")
        print(name, "PASS", error)
        source.write_bytes(original)
finally:
    source.write_bytes(original)
    if hashlib.sha256(source.read_bytes()).hexdigest() != before:
        raise RuntimeError("source restoration failed")
print("source restoration PASS")
