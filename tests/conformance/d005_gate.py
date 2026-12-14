# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Run the targeted D005 SDK and ABI gate on a clean Windows x64 checkout."""

import argparse
import ast
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
WHEEL_SOURCE = "549533121ce1b26cb6494c1a7ec8240f4090c47d"
WHEELS = {
    "ordinary": "2a3f971e838c5ed538d47590eb595704ce71449fde73a5d10f98fff92f88a7ec",
    "synthetic": "d6a87380477a5bd751072bf38a837e91f973650e29e9dc64cb2f8377e3c7e84d",
}
RUST_ARCHIVE = "5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3"
RUST_SOURCE = "9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args, cwd=ROOT, env=None, capture=False, timeout=600):
    return subprocess.run(
        args, cwd=cwd, env=env, check=True, capture_output=capture, timeout=timeout,
    ).stdout


def git(*args):
    return run("git", *args, capture=True)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def verify_archive(candidate, archive_path):
    contents = run("wsl.exe", "-d", "Ubuntu-24.04", "-u", "root",
                   "--", "cat", "--", archive_path, capture=True)
    require(digest(contents) == RUST_ARCHIVE, "Rust SDK archive digest mismatch")
    git("diff", "--exit-code", RUST_SOURCE, candidate, "--", "scripts/package/rust-sdk.sh")

    prefix = "fdemailclassifier-rust-sdk/"
    payload = {}
    with tarfile.open(fileobj=io.BytesIO(contents), mode="r:gz") as archive:
        for member in archive:
            if member.isdir():
                continue
            require(member.isfile() and member.name.startswith(prefix),
                    f"Unexpected Rust SDK archive entry {member.name}")
            path = member.name.removeprefix(prefix)
            require(path not in payload, f"Duplicate Rust SDK payload {path}")
            payload[path] = archive.extractfile(member).read()

    checksums = {}
    for line in payload.pop("SHA256SUMS").decode("ascii").splitlines():
        checksum, path = line.split("  ./", 1)
        require(path not in checksums, f"Duplicate Rust SDK manifest entry {path}")
        checksums[path] = checksum
    actual = {path: digest(data) for path, data in payload.items()}
    require(len(checksums) == 154 and checksums == actual, "Rust SDK manifest mismatch")
    require(digest(payload["NOTICE"] + b"\ncorrupt\n") != checksums["NOTICE"],
            "Rust SDK manifest accepted the altered synthetic copy of NOTICE")
    inputs = payload.pop("BUILD-INPUTS.txt").decode("ascii").splitlines()
    require(f"source_commit={RUST_SOURCE}" in inputs and "target=x86_64-unknown-linux-gnu" in inputs,
            "Rust SDK build input identity mismatch")
    del payload["README.md"]  # The assembly script generates this file.
    for path, data in payload.items():
        require(git("cat-file", "blob", f"{candidate}:{path}") == data,
                f"Rust SDK payload differs from the frozen source at {path}")
    print(f"PASS: Rust SDK archive {RUST_ARCHIVE}, 154 checksums, "
          f"{len(payload)} frozen Git blobs and altered NOTICE rejected", flush=True)


def check_installed_wheel(wheel, mode, work):
    with wheel.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == WHEELS[mode],
                f"{mode} wheel digest mismatch")
    with zipfile.ZipFile(wheel) as package:
        members = package.namelist()
        require(sum(name.endswith(".pyd") for name in members) == 1, "Expected one extension")
        require("fdemailclassifier/py.typed" in members, "Missing installed typing marker")
        ast.parse(package.read("fdemailclassifier/_native.pyi"))
        require(not any(name.endswith((".gguf", ".safetensors")) for name in members),
                "Wheel includes model weights")

    environment = work / mode
    run(sys.executable, "-I", "-B", "-m", "venv", environment)
    python = environment / "Scripts" / "python.exe"
    run(python, "-I", "-B", "-m", "pip", "--disable-pip-version-check", "install",
        "--no-index", "--no-deps", wheel)
    cases = ["test_test_only_feature_is_explicit", "test_unadmitted_model_fails_closed"]
    if mode == "synthetic":
        cases += ["test_selected_worker_result_and_active_cancellation_through_python",
                  "test_fixed_session_uses_submit_but_rejects_all_other_raw_input"]
    check = """
from pathlib import Path
import sys
import unittest
import fdemailclassifier
from fdemailclassifier import _native

for module in (fdemailclassifier, _native):
    if not Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise RuntimeError(f"Imported {module.__name__} outside the wheel installation")
sys.path.insert(0, sys.argv[1])
from test_binding import PythonBindingTests
suite = unittest.TestSuite(PythonBindingTests(name) for name in sys.argv[2:])
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful() or bool(result.skipped))
"""
    env = dict(os.environ, FDEC_EXPECT_SYNTHETIC=str(int(mode == "synthetic")))
    run(python, "-I", "-B", "-c", check, ROOT / "bindings/python/tests", *cases,
        cwd=work, env=env)
    print(f"PASS: {mode} installed wheel {WHEELS[mode]}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, help="Full frozen Git commit SHA")
    parser.add_argument("--ordinary-wheel", type=Path, required=True)
    parser.add_argument("--synthetic-wheel", type=Path, required=True)
    parser.add_argument("--wsl-rust-archive", required=True, help="Absolute Ubuntu archive path")
    args = parser.parse_args()
    require(sys.platform == "win32" and sys.maxsize > 2**32, "Windows x64 is required")
    require(git("rev-parse", "HEAD").decode().strip() == args.candidate
            and not git("status", "--porcelain"), "The frozen candidate checkout must be clean")
    print(f"Candidate {args.candidate} tree {git('rev-parse', 'HEAD^{tree}').decode().strip()}",
          flush=True)
    git("diff", "--exit-code", WHEEL_SOURCE, args.candidate, "--",
        "bindings/python", "crates", "rust-toolchain.toml", "Cargo.toml", "Cargo.lock")
    verify_archive(args.candidate, args.wsl_rust_archive)

    with tempfile.TemporaryDirectory(prefix="fdec-d005-gate-") as directory:
        work = Path(directory)
        for mode, wheel in (("ordinary", args.ordinary_wheel), ("synthetic", args.synthetic_wheel)):
            check_installed_wheel(wheel.resolve(strict=True), mode, work)
        run(sys.executable, "-I", "-B", ROOT / "tests/conformance/run.py",
            "--wheel", args.synthetic_wheel.resolve(strict=True))
        env = dict(os.environ, CARGO_NET_OFFLINE="true", CARGO_TARGET_DIR=str(work / "target"))
        for language in ("c", "cpp"):
            run("powershell.exe", "-NoProfile", "-File", ROOT / f"examples/{language}/verify.ps1",
                env=env)
            print(f"PASS: linked {language} ABI and ownership consumers", flush=True)
    require(not git("status", "--porcelain"), "Gate modified the frozen candidate")
    print("PASS: D005 Windows x64 SDK and ABI integration and exact Linux Rust SDK archive")


if __name__ == "__main__":
    main()
