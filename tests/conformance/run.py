# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Run the Windows x64 cross-language contract locally with a synthetic wheel."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIXTURE = ["Synthetic subject", "Synthetic body", "", "0"]
EXPECTED_RESULT = {
    "schema_version": "1",
    "status": "classified",
    "topics": ["finance"],
    "priority": "urgent",
    "security": {"spam": "flagged", "phishing": "clear", "malware": "unknown"},
    "suggested_action": "reply",
}
ERRORS = {
    "invalid_attempts": {
        "rust": "InvalidSettings", "c": "4", "cpp": "4", "python": "InvalidInputError",
    },
    "missing_body": {
        "rust": "EmptyBody", "c": "3", "cpp": "3", "python": "InvalidInputError",
    },
    "cancelled": {
        "rust": "Cancelled", "c": "8", "cpp": "8", "python": "CancelledError",
    },
}


def run(args, cwd=ROOT, capture=False, timeout=300):
    return subprocess.run(
        args, cwd=cwd, check=True, text=True, encoding="utf-8",
        stdout=subprocess.PIPE if capture else None, timeout=timeout,
    ).stdout


def build_probes(work):
    target = work / "target"
    messages = run([
        "cargo", "build", "--offline", "--locked", "-p", "fdemailclassifier-ffi",
        "--lib", "--features", "synthetic-fixtures", "--message-format=json-render-diagnostics",
        "--target-dir", target,
    ], capture=True)
    rlibs = {}
    for line in messages.splitlines():
        message = json.loads(line)
        if message["reason"] == "compiler-artifact":
            for filename in message["filenames"]:
                if filename.endswith(".rlib"):
                    rlibs[message["target"]["name"]] = filename

    debug = target / "debug"
    rust_exe, c_exe, cpp_exe = (debug / name for name in ("probe-rust.exe", "probe-c.exe", "probe-cpp.exe"))
    run([
        "rustc", "--edition=2024", "-Dwarnings", "-L", f"dependency={debug / 'deps'}",
        "--extern", f"fdemailclassifier_core={rlibs['fdemailclassifier_core']}",
        "--extern", f"serde_json={rlibs['serde_json']}", HERE / "probe.rs", "-o", rust_exe,
    ], cwd=work)

    import_library = debug / "fdemailclassifier_ffi.dll.lib"
    run([
        "clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-DFDEC_ENABLE_SYNTHETIC_FIXTURES",
        "-I", ROOT / "include", HERE / "probe.c", import_library, "-o", c_exe,
    ], cwd=work)
    run([
        "clang-cl", "/std:c++17", "/EHsc", "/W4", "/WX", "/DFDEC_ENABLE_SYNTHETIC_FIXTURES",
        f"/I{ROOT / 'include'}", f"/I{ROOT / 'bindings/cpp'}", HERE / "probe.cpp",
        f"/Fe:{cpp_exe}", "/link", import_library,
    ], cwd=work)
    return {"rust": [rust_exe], "c": [c_exe], "cpp": [cpp_exe]}


def installed_python(wheel, work):
    environment = work / "python"
    run([sys.executable, "-I", "-B", "-m", "venv", environment])
    python = environment / "Scripts" / "python.exe"
    run([python, "-I", "-B", "-m", "pip", "--disable-pip-version-check", "install",
         "--no-index", "--no-deps", wheel])
    return [python, "-I", "-B", HERE / "probe.py"]


def unique_object(fields):
    result = dict(fields)
    if len(result) != len(fields):
        raise ValueError("classification contains a duplicate JSON member")
    return result


def compare(sdk, output):
    before, invalid, after_invalid, missing, after_missing, cancelled = output.splitlines()
    for stage, raw in (("initial", before), ("after invalid attempts", after_invalid),
                       ("after missing body", after_missing)):
        actual = json.loads(raw, object_pairs_hook=unique_object)
        if actual != EXPECTED_RESULT:
            raise AssertionError(f"{sdk} {stage} classification did not match the complete fixture")
    observations = dict(zip(ERRORS, (invalid, missing, cancelled), strict=True))
    for scenario, observed in observations.items():
        if observed != ERRORS[scenario][sdk]:
            raise AssertionError(f"{sdk} {scenario} returned unexpected error {observed!r}")
    return observations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True, help="Local synthetic-fixtures wheel")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        parser.error("this runner requires 64-bit Windows")

    wheel = args.wheel.resolve(strict=True)
    with wheel.open("rb") as stream:
        print(f"wheel SHA-256 {hashlib.file_digest(stream, 'sha256').hexdigest()}", flush=True)

    observations = {}
    with tempfile.TemporaryDirectory(prefix="fdec-conformance-") as directory:
        work = Path(directory)
        commands = build_probes(work)
        commands["python"] = installed_python(wheel, work)
        for sdk, command in commands.items():
            classify = run(command + FIXTURE + ["classify"], cwd=work, capture=True, timeout=30)
            cancel = run(command + FIXTURE + ["cancel"], cwd=work, capture=True, timeout=30)
            observations[sdk] = compare(sdk, classify + cancel)

    print(json.dumps({"result": EXPECTED_RESULT, "native_errors": observations}, sort_keys=True))
    print("PASS: Rust, C, C++, and Python agree on the complete fixture and recover after errors")


if __name__ == "__main__":
    main()
