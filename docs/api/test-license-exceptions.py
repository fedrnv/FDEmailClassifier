"""Exercise exact cargo-deny exceptions without touching repository inputs."""

from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "deny.toml"
FIXTURE_ROOT = ROOT / "target" / "fdec258-license-fixtures"


def run_case(name: str, package: str, version: str, license_: str, accepted: bool) -> None:
    case = Path(tempfile.mkdtemp(prefix=f"{name}-", dir=FIXTURE_ROOT))
    dependency = case / "dependency"
    (case / "src").mkdir()
    (dependency / "src").mkdir(parents=True)
    (case / "Cargo.toml").write_text(
        '[workspace]\n[package]\nname="license-fixture"\nversion="0.0.0"\n'
        'edition="2021"\nlicense="MIT"\n[dependencies]\n'
        f'dependency={{package="{package}",path="dependency"}}\n', encoding="utf-8"
    )
    (dependency / "Cargo.toml").write_text(
        f'[package]\nname="{package}"\nversion="{version}"\nedition="2021"\n'
        f'license="{license_}"\n', encoding="utf-8"
    )
    (case / "src" / "lib.rs").write_text("", encoding="utf-8")
    (dependency / "src" / "lib.rs").write_text("", encoding="utf-8")
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=case, check=True)
    result = subprocess.run(
        ["cargo", "deny", "--frozen", "--config", str(CONFIG), "check", "licenses"],
        cwd=case, text=True, encoding="utf-8", errors="replace", capture_output=True, check=False,
    )
    if (result.returncode == 0) != accepted:
        raise AssertionError(f"{name}: unexpected result\n{result.stdout}\n{result.stderr}")
    if not accepted and "error[rejected]" not in result.stderr:
        raise AssertionError(f"{name}: failure was not a license rejection\n{result.stderr}")
    print(f"PASS: {name}")


def main() -> None:
    before = hashlib.sha256(CONFIG.read_bytes()).digest()
    FIXTURE_ROOT.mkdir(parents=True, exist_ok=True)
    run_case("exact-bsd", "subtle", "2.6.1", "BSD-3-Clause", True)
    run_case("other-version", "subtle", "2.6.2", "BSD-3-Clause", False)
    run_case("other-package", "other-bsd", "2.6.1", "BSD-3-Clause", False)
    run_case("other-expression", "subtle", "2.6.1", "GPL-3.0-only", False)
    run_case("exact-llvm", "target-lexicon", "0.12.16", "Apache-2.0 WITH LLVM-exception", True)
    run_case("other-llvm-version", "target-lexicon", "0.12.17", "Apache-2.0 WITH LLVM-exception", False)
    run_case("exact-matchit", "matchit", "0.8.4", "MIT AND BSD-3-Clause", True)
    run_case("other-matchit-version", "matchit", "0.8.5", "MIT AND BSD-3-Clause", False)
    run_case("other-router-package", "other-router", "0.8.4", "MIT AND BSD-3-Clause", False)
    if hashlib.sha256(CONFIG.read_bytes()).digest() != before:
        raise AssertionError("repository license configuration changed")
    print(f"Fixtures retained under {FIXTURE_ROOT}")


if __name__ == "__main__":
    main()
