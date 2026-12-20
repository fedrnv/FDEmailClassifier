# SPDX-License-Identifier: Apache-2.0
"""D008 offline integration gate. Run under Invoke-LocalVerification.ps1."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PRODUCER = "93dbbe9d360fa11cb92713390ecc991c2fd5d85b"
ARCHIVE = "fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz"
SHA256 = "97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f"
RECEIPT_SHA256 = "d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae"
BACKEND = "08eb43300c7052902f57b722586ba7e564009e9f"
COMPAT = ("x86_64-unknown-linux-gnu", "fdec-c-abi/1", "gguf/3")
FDUPDATE = ROOT / "docs/release/fdupdate"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args, cwd=ROOT, capture=False, env=None):
    return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=capture).stdout


def archive_inputs(directory):
    archive = directory / ARCHIVE
    receipt = directory / "SHA256SUMS"
    require(archive.stat().st_size == 330489 and digest(archive) == SHA256, "SDK archive identity differs")
    require(digest(receipt) == RECEIPT_SHA256 and receipt.read_text().split() == [SHA256, ARCHIVE],
            "SDK outer receipt differs")
    run("git", "merge-base", "--is-ancestor", PRODUCER, "HEAD")
    with tarfile.open(archive, "r:gz") as payload:
        members = {member.name.split("/", 1)[1]: member for member in payload if member.isfile()}
        tracked = []
        for name, member in members.items():
            contents = payload.extractfile(member).read()
            if name == "BUILD-INPUTS.txt":
                require(PRODUCER.encode() in contents, "SDK build inputs have the wrong producer")
            elif name not in ("README.md", "SHA256SUMS"):
                require(run("git", "show", f"{PRODUCER}:{name}", capture=True) == contents,
                        f"SDK archive member differs from producer: {name}")
                tracked.append(name)
        require(len(tracked) == 210, "SDK tracked inventory differs")
        sums = payload.extractfile(members["SHA256SUMS"]).read().decode().splitlines()
        require(len(sums) == 212 and len(set(sums)) == 212, "SDK checksum inventory differs")
        for line in sums:
            expected, name = line.split("  ./", 1)
            contents = payload.extractfile(members[name]).read()
            require(hashlib.sha256(contents).hexdigest() == expected, f"SDK internal digest differs: {name}")
    run("git", "diff", "--exit-code", PRODUCER, "HEAD", "--", "scripts/package/rust-sdk.sh", *tracked)
    print(f"PASS: SDK {SHA256} from {PRODUCER} matches current package inputs", flush=True)
    return archive, receipt


def verify_reused_inputs():
    checkpoints = {
        "48adb6d6929f44a2e51a0e1648af41cf0fe6d1d2": (
            ".github/workflows/build.yml", "scripts/build/package.ps1", "scripts/build/CMakeLists.txt",
            "scripts/build/maturin.txt", "scripts/build/consumer.c", "scripts/build/consumer.cpp",
            "bindings/python", "crates", "examples", "include", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml",
        ),
        "7ba446f9413e59d9560e8093b244c29957d00eab": (
            "crates", "examples", "include", "schemas", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml",
        ),
        "26e7edb903d946cea2619d448f77f95c19c6f45d": (
            "docs/release/rollback/README.md", ".github/workflows/cleanup.yml",
        ),
    }
    for checkpoint, paths in checkpoints.items():
        run("git", "merge-base", "--is-ancestor", checkpoint, "HEAD")
        run("git", "diff", "--exit-code", checkpoint, "HEAD", "--", *paths)
    print("PASS: inherited Windows package, Linux native and rollback inputs are unchanged", flush=True)


def pinned_publisher(upstream, scratch):
    tree = run("git", "-C", upstream, "rev-parse", f"{BACKEND}^{{tree}}", capture=True).decode().strip()
    require(tree == "ce9e6ee044ead628c6e44c6f2beba8b4a5a36fc8", "FDUpdate backend tree differs")
    expected = {
        "Cargo.lock": "9ba45944dc1958e874194996e3bc3c2fc9516edde48a75e5c65253befde5eec6",
        ".cargo/config.toml": "2fea7151002d31a1593dba027576521f3ea2188d80833e51444f9bbe3ea1624c",
        "crates/fdupdate-github-publisher/tests/gateway.rs":
            "779cfbf077428a7413f661de685135c5a546579f566087b37c3f15cd1c4a425a",
        "crates/fdupdate-repository-registry/tests/publication_scopes.rs":
            "f080f298a26d79b9fa2f69c9ba0af716fb064c8256c7f6cf58063298609e2dff",
        "crates/fdupdate-repository-registry/tests/repository_keys.rs":
            "4fd0206692979b87f3b9ada6ab8382d7cd5829087a78523078cec5023274682c",
        "docs/examples/github-actions/fdupdate-publish.py":
            "b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08",
    }
    publisher = scratch / "publisher.py"
    for path, checksum in expected.items():
        data = run("git", "-C", upstream, "show", f"{BACKEND}:{path}", capture=True)
        require(hashlib.sha256(data).hexdigest() == checksum, f"FDUpdate fixture input differs: {path}")
        if path.endswith("/fdupdate-publish.py"):
            publisher.write_bytes(data)
    print(f"PASS: pinned FDUpdate inputs {BACKEND}, backend tree {tree}", flush=True)
    return publisher


def configure_cargo(registry, scratch):
    lock = tomllib.loads((ROOT / "scripts/release/Cargo.lock").read_text())
    packages = [item for item in lock["package"] if "source" in item]
    crates_index = "index.crates.io-1949cf8c6b5b557f"
    home = scratch / "cargo"
    cache = home / "registry/cache" / crates_index
    cache.mkdir(parents=True)
    index = registry / "index" / crates_index
    destination = home / "registry/index" / crates_index
    destination.mkdir(parents=True)
    shutil.copyfile(index / "config.json", destination / "config.json")
    for item in packages:
        name, version = item["name"], item["version"]
        require(item["source"] == "registry+https://github.com/rust-lang/crates.io-index",
                f"Unexpected dependency source: {name}")
        crate = f"{name}-{version}.crate"
        shutil.copyfile(registry / "cache" / crates_index / crate, cache / crate)
        require(digest(cache / crate) == item["checksum"], f"Locked crate differs: {crate}")
        if len(name) < 3:
            relative = Path(str(len(name)), name)
        elif len(name) == 3:
            relative = Path("3", name[0], name)
        else:
            relative = Path(name[:2], name[2:4], name)
        target = destination / ".cache" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(index / ".cache" / relative, target)
    os.environ.update(CARGO_HOME=str(home), CARGO_NET_OFFLINE="true")


def write_json(path, value):
    path.write_text(json.dumps(value) + "\n", encoding="utf-8", newline="\n")


def bridge(scratch, archive, receipt, publisher, verifier):
    repo = scratch / "fixture"
    inbox = scratch / "inbox"
    inbox.mkdir()
    sdk = inbox / ARCHIVE
    shutil.copyfile(archive, sdk)
    recipe = repo / ".github/workflows/publish.yml"
    recipe.parent.mkdir(parents=True)
    shutil.copyfile(FDUPDATE / "fdupdate-release.yml", recipe)
    approval = repo / "docs/release/fdupdate/release-manifest.json"
    approval.parent.mkdir(parents=True)
    signed, key, seed, signature = [scratch / name for name in ("signed.json", "key", "seed", "signature")]
    version = "0.0.9+item.10"
    evidence = "a" * 64
    target = {
        "origin": "https://updates.example.invalid", "project_key": "fixture-public-channel",
        "key_id": "fixture-key", "product": "fixture-product", "component": "fixture-sdk",
        "platform": "linux", "architecture": "x86_64", "artifact": ARCHIVE,
        "comment": "Free of charge. Commercial use allowed under applicable license terms. Synthetic release.",
    }
    asset = {"name": ARCHIVE, "sha256": SHA256, "bytes": archive.stat().st_size}
    write_json(approval, {
        "schema": "fdec-fdupdate-manifest/v2", "version": version, "target": "sdk",
        "package_source": PRODUCER, "sha256": SHA256, "bytes": asset["bytes"],
        "d007": "sha256:" + evidence, "d008": "sha256:" + evidence, "operator": "sha256:" + evidence,
        "code_license": "sha256:" + evidence, "model": None, "publication": target,
    })
    run("git", "init", "-q", "--template=", cwd=repo)
    run("git", "config", "core.autocrlf", "false", cwd=repo)
    run("git", "add", "--", recipe, approval, cwd=repo)
    run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "Synthetic D008 approval", cwd=repo)
    revision = run("git", "rev-parse", "HEAD", cwd=repo, capture=True).decode().strip()
    # Public Ed25519 test vector. Every approval and destination value is synthetic.
    seed.write_bytes(bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"))
    key.write_bytes(bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"))
    write_json(signed, {
        "schema": "fdec-artifact-manifest/v1", "version": version,
        **dict(zip(("platform", "abi", "model_format"), COMPAT)),
        "provenance": {"source_commit": PRODUCER, "build_recipe_sha256": digest(ROOT / "scripts/package/rust-sdk.sh")},
        "artifacts": [dict(asset, kind="sdk", url=f"https://assets.example.org/{ARCHIVE}", license_evidence_sha256=evidence)],
    })
    try:
        run(verifier, "sign", signed, inbox, seed, signature, *COMPAT)
    finally:
        seed.unlink()
    stage_env = dict(
        os.environ, GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY="fedrnv/FDEmailClassifier",
        GITHUB_REF="refs/heads/main", GITHUB_WORKFLOW_REF="fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main",
        GITHUB_SHA=revision, FDUPDATE_APPROVED_SHA=revision, FDUPDATE_APPROVED_MODEL_SHA256="",
        FDUPDATE_TARGET="sdk", RELEASE_VERSION=version, PUBLICATION_COMMENT=target["comment"],
        FDUPDATE_ORIGIN=target["origin"], FDUPDATE_PROJECT_KEY=target["project_key"], FDUPDATE_KEY_ID=target["key_id"],
        FDUPDATE_APPROVED_MANIFEST_SHA256=digest(approval), FDUPDATE_VERIFIER_SHA256=digest(verifier),
        FDUPDATE_PUBLIC_KEY_SHA256=digest(key), FDUPDATE_SIGNED_MANIFEST_SHA256=digest(signed),
        FDUPDATE_SIGNATURE_SHA256=digest(signature), FDUPDATE_SIGNED_PLATFORM=COMPAT[0],
        FDUPDATE_SIGNED_ABI=COMPAT[1], FDUPDATE_SIGNED_MODEL_FORMAT=COMPAT[2],
    )
    command = ("powershell", "-NoProfile", "-File", FDUPDATE / "Stage-Release.ps1",
               "-Workspace", repo, "-Inbox", inbox, "-Publisher", publisher, "-Verifier", verifier,
               "-TrustedPublicKey", key, "-SignedManifest", signed, "-DetachedSignature", signature)
    stage = repo / ".fdupdate-stage"
    original = sdk.read_bytes()
    changed = bytes([original[0] ^ 1]) + original[1:]
    sdk.write_bytes(changed)
    rejected = subprocess.run(command, cwd=ROOT, env=stage_env, capture_output=True)
    require(rejected.returncode != 0 and b"Staged artifact integrity differs" in rejected.stderr
            and not stage.exists() and sdk.read_bytes() == changed,
            f"Tampered archive did not fail cleanly before staging: {rejected.stderr!r}")
    sdk.write_bytes(original)
    run(*command, env=stage_env)
    require(digest(stage / ARCHIVE) == SHA256, "Staged archive digest differs")
    run(sys.executable, "-I", "-S", "-B", ROOT / "scripts/fdupdate/test_publication.py",
        stage, approval, env=stage_env)

    plan = scratch / "candidate.json"
    write_json(plan, {
        "schema": "fdec-code-distribution/v1", "source_commit": PRODUCER, "version": "0.0.9.10",
        "checksums": "SHA256SUMS",
        "targets": {"github": {"tag": "v0.0.9.10", "archives": [ARCHIVE]},
                    "crates_io": None, "pypi": None, "ghcr": None},
    })
    # Both consumers use the same signed manifest, signature and staged bytes.
    shutil.copyfile(receipt, stage / "SHA256SUMS")
    dry_run = ("node", ROOT / "scripts/publish/dry-run.cjs")
    signed_args = (plan, stage, digest(plan), signed, signature, verifier, digest(verifier), key, *COMPAT)
    for data in (run(*dry_run, "--dry-run", plan, stage, capture=True),
                 run(*dry_run, "--signed-dry-run", *signed_args, capture=True)):
        report = json.loads(data)
        require(report["issuance_enabled"] is False and report["source_commit"] == PRODUCER
                and report["artifacts"] == [asset], "Distribution preflight disagrees with staged SDK identity")
    (stage / ARCHIVE).write_bytes(changed)
    (stage / "SHA256SUMS").write_text(f"{digest(stage / ARCHIVE)}  {ARCHIVE}\n", newline="\n")
    rejected = subprocess.run((*dry_run, "--signed-dry-run", *signed_args), cwd=ROOT, capture_output=True)
    require(rejected.returncode == 1 and not rejected.stdout and b"FDEC-051 verifier rejected" in rejected.stderr,
            f"Signed preflight accepted tampering or emitted partial output: {rejected.stderr!r}")
    require(digest(archive) == SHA256 and digest(receipt) == RECEIPT_SHA256 and sdk.read_bytes() == original,
            "Retained archive, receipt or stage input changed")
    print("PASS: same SDK through FDUpdate mock receipt and GitHub preflight; tampering rejected", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--sdk-dir", required=True, type=Path)
    parser.add_argument("--fdupdate", required=True, type=Path)
    parser.add_argument("--cargo-registry", required=True, type=Path)
    args = parser.parse_args()
    head = run("git", "rev-parse", "HEAD", capture=True).decode().strip()
    require(head == args.candidate and not run("git", "status", "--porcelain", capture=True),
            "Gate requires the exact clean candidate")
    checkout_local = (ROOT / "local").resolve(strict=True)
    temp = Path(os.environ["TEMP"]).resolve(strict=True)
    target = Path(os.environ["CARGO_TARGET_DIR"]).resolve(strict=True)
    require(temp.parent == target.parent and temp.parent.parent == checkout_local
            and temp.parent.name.startswith("verification-") and (temp.parent / ".owner").is_file(),
            "Run with the managed verification helper")
    scratch = temp / "d008"
    scratch.mkdir()
    os.environ.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp))
    archive, receipt = archive_inputs(args.sdk_dir.resolve())
    verify_reused_inputs()
    publisher = pinned_publisher(args.fdupdate.resolve(), scratch)
    configure_cargo(args.cargo_registry.resolve(), scratch)
    print(f"Candidate {head} tree {run('git', 'rev-parse', 'HEAD^{tree}', capture=True).decode().strip()}", flush=True)
    release = ("--manifest-path", "scripts/release/Cargo.toml", "--locked", "--offline")
    run("powershell", "-NoProfile", "-Command",
        "$ErrorActionPreference = 'Stop'; . ./scripts/validate_tasks/identity.ps1; "
        ". ./scripts/build/workflow-policy.ps1; Assert-HostedBuildGraph (Get-Location).Path")
    run("powershell", "-NoProfile", "-File", "docs/release/rollback/test-workflow-policy.ps1")
    run("cargo", "+1.98.0", "test", *release)
    run("cargo", "+1.98.0", "build", *release)
    verifier = target / "debug/fdec-release-manifest.exe"
    bridge(scratch, archive, receipt, publisher, verifier)
    run("powershell", "-NoProfile", "-File", FDUPDATE / "Test-StageRelease.ps1",
        "-CanonicalPublisher", publisher, "-Verifier", verifier, "-Python", sys.executable)
    run("node", "--test", "scripts/publish/test-dry-run.cjs", env=dict(os.environ, FDEC_RELEASE_VERIFIER=str(verifier)))
    run("node", "--test", "docs/release/rollback/cleanup.test.cjs")
    run("powershell", "-NoProfile", "-File", "scripts/version/Test-VersionPublication.ps1")
    require(not run("git", "status", "--porcelain", capture=True), "Gate altered the candidate")
    print("PASS: D008 targeted local gate", flush=True)


if __name__ == "__main__":
    main()
