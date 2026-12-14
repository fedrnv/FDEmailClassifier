#!/usr/bin/env python3
# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Run the targeted D004 software gate on Linux CPU with a technical GGUF."""

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys


FIXTURE_SHA256 = "88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604"
FOCUSED = (
    "email::tests::",
    "classifier::tests::",
    "schema::tests::",
    "inference::tests::",
    "models::tests::",
    "runtime::tests::",
)
NATIVE = (
    "inference::tests::cpu_load_tokenize_and_generate_deterministically_on_technical_model",
    "inference::tests::cpu_loads_a_sealed_linux_file_descriptor",
    "models::tests::synthetic_cache_candidate_loads_before_atomic_activation",
    "runtime::tests::owned_cpu_session_runs_synthetic_message_with_technical_model",
    "runtime::tests::owned_cpu_session_uses_bound_evaluated_descriptor",
)


def main():
    if len(sys.argv) != 3 or sys.platform != "linux":
        sys.exit("usage (Linux CPU): d004.py SOURCE_DIR TECHNICAL_GGUF")
    source = Path(sys.argv[1]).resolve(strict=True)
    fixture = Path(sys.argv[2]).resolve(strict=True)
    if fixture.stat().st_size != 125_024 or hashlib.sha256(fixture.read_bytes()).hexdigest() != FIXTURE_SHA256:
        sys.exit("D004 requires the pinned seed-253 random-weight technical GGUF")
    env = os.environ.copy()
    env["FDEC_TEST_GGUF"] = str(fixture)
    cargo = [
        "cargo", "test", "--locked", "--offline", "-p", "fdemailclassifier-core",
        "--features", "llama-cpp", "--lib",
    ]
    selectors = [(name, False) for name in FOCUSED] + [(name, True) for name in NATIVE]
    for name, exact in selectors:
        command = cargo + [name] + (["--", "--ignored", "--exact"] if exact else [])
        print(f"RUN {name}", flush=True)
        result = subprocess.run(
            command, cwd=source, env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, timeout=600, check=False,
        )
        print(result.stdout, end="", flush=True)
        summary = re.search(r"^test result: ok\. (\d+) passed;", result.stdout, re.MULTILINE)
        count = int(summary.group(1)) if summary else 0
        if result.returncode or count < 1 or (exact and count != 1):
            sys.exit(f"FAIL {name}: exit {result.returncode}, {count} passed")
        print(f"PASS {name}: exit 0, {count} passed", flush=True)
    print(f"D004 gate: {len(selectors)}/{len(selectors)} PASS", flush=True)


if __name__ == "__main__":
    main()
