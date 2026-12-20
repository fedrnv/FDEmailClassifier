use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

use ed25519_dalek::{Signature, Signer, SigningKey};
use serde_json::{Value, json};

const EXAMPLE: &[u8] = include_bytes!("../../../docs/release/artifact-manifest-v1.example.json");
const PLATFORM: &str = "x86_64-pc-windows-msvc";
const ABI: &str = "fdec-c-abi/1";
const MODEL: &str = "gguf/3";
const SEED: [u8; 32] = [7; 32];

struct Fixture(PathBuf);

impl Fixture {
    fn new(name: &str) -> Self {
        let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR"))
            .join(format!("{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        let fixture = Self(path);
        fs::create_dir(fixture.0.join("assets")).unwrap();
        fixture.write("assets/sdk.tar.gz", b"sdk");
        fixture.write("assets/model.tar.xz", b"model");
        fixture.write("seed.bin", &SEED);
        fixture.write(
            "trusted.bin",
            SigningKey::from_bytes(&SEED).verifying_key().as_bytes(),
        );
        fixture.write("manifest.json", EXAMPLE);
        fixture
    }

    fn write(&self, name: &str, bytes: &[u8]) {
        fs::write(self.0.join(name), bytes).unwrap();
    }

    fn run(&self, mode: &str, key: &str, compatibility: [&str; 3]) -> Output {
        Command::new(env!("CARGO_BIN_EXE_fdec-release-manifest"))
            .current_dir(&self.0)
            .args([mode, "manifest.json", "assets", key, "manifest.sig"])
            .args(compatibility)
            .output()
            .unwrap()
    }

    fn sign(&self) -> Output {
        self.run("sign", "seed.bin", [PLATFORM, ABI, MODEL])
    }

    fn verify(&self) -> Output {
        self.run("verify", "trusted.bin", [PLATFORM, ABI, MODEL])
    }

    fn signature(&self) -> PathBuf {
        self.0.join("manifest.sig")
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

fn passed(output: Output) {
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
}

fn rejected(output: Output, diagnostic: &str) {
    assert!(!output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains(diagnostic),
        "expected {diagnostic:?}, got {stderr:?}"
    );
}

#[test]
fn signs_and_verifies_exact_bytes_and_keeps_existing_signature() {
    let fixture = Fixture::new("roundtrip");
    passed(fixture.sign());
    passed(fixture.verify());
    let detached = fs::read(fixture.signature()).unwrap();
    let mut message = b"fdec-artifact-manifest/v1\0".to_vec();
    message.extend_from_slice(EXAMPLE);
    SigningKey::from_bytes(&SEED)
        .verifying_key()
        .verify_strict(&message, &Signature::from_slice(&detached).unwrap())
        .unwrap();

    rejected(fixture.sign(), "fdec-release-manifest:");
    assert_eq!(fs::read(fixture.signature()).unwrap(), detached);
    let temporary_files = fs::read_dir(&fixture.0)
        .unwrap()
        .any(|entry| entry.unwrap().path().extension() == Some("tmp".as_ref()));
    assert!(!temporary_files);
    assert_eq!(fs::read(fixture.0.join("manifest.json")).unwrap(), EXAMPLE);
}

#[test]
fn rejects_missing_wrong_or_changed_signature_inputs() {
    let fixture = Fixture::new("authentication");
    rejected(fixture.verify(), "fdec-release-manifest:");
    passed(fixture.sign());
    fixture.write(
        "wrong.bin",
        SigningKey::from_bytes(&[8; 32]).verifying_key().as_bytes(),
    );
    rejected(
        fixture.run("verify", "wrong.bin", [PLATFORM, ABI, MODEL]),
        "signature verification failed",
    );
    fixture.write("oversize.bin", &[0; 33]);
    rejected(
        fixture.run("verify", "oversize.bin", [PLATFORM, ABI, MODEL]),
        "incorrect input length",
    );
    let mut altered = EXAMPLE.to_vec();
    altered.push(b'\n');
    fixture.write("manifest.json", &altered);
    rejected(fixture.verify(), "signature verification failed");
    fixture.write("manifest.json", EXAMPLE);
    let mut detached = fs::read(fixture.signature()).unwrap();
    detached[0] ^= 1;
    fixture.write("manifest.sig", &detached);
    rejected(fixture.verify(), "signature verification failed");
}

#[test]
fn rejects_missing_mutated_and_incompatible_assets() {
    let fixture = Fixture::new("assets");
    passed(fixture.sign());
    let signature = fs::read(fixture.signature()).unwrap();
    for compatibility in [
        ["x86_64-unknown-linux-gnu", ABI, MODEL],
        [PLATFORM, "fdec-c-abi/2", MODEL],
        [PLATFORM, ABI, "gguf/4"],
    ] {
        rejected(
            fixture.run("verify", "trusted.bin", compatibility),
            "expected compatibility",
        );
    }
    fixture.write("assets/sdk.tar.gz", b"bad");
    rejected(fixture.verify(), "SHA-256 mismatch");
    rejected(fixture.sign(), "SHA-256 mismatch");
    assert_eq!(fs::read(fixture.signature()).unwrap(), signature);
    fs::remove_file(fixture.0.join("assets/sdk.tar.gz")).unwrap();
    rejected(fixture.verify(), "cannot open artifact");
    fixture.write("assets/sdk.tar.gz", b"sdk!");
    rejected(fixture.verify(), "artifact size mismatch");
}

#[test]
fn rejects_malformed_unsafe_and_unapproved_manifests_even_when_signed() {
    let fixture = Fixture::new("manifest");
    let valid: Value = serde_json::from_slice(EXAMPLE).unwrap();
    for (pointer, replacement, expected) in [
        (
            "/schema",
            json!("fdec-artifact-manifest/v2"),
            "unsupported artifact manifest schema",
        ),
        ("/version", json!("01.0.0"), "version must be SemVer"),
        (
            "/provenance/source_commit",
            json!("000"),
            "invalid source commit",
        ),
        (
            "/artifacts/0/name",
            json!("../sdk.tar.gz"),
            "unsafe or duplicate artifact name",
        ),
        (
            "/artifacts/0/name",
            json!("nul.gz"),
            "unsafe or duplicate artifact name",
        ),
        (
            "/artifacts/0/url",
            json!("https://example.com@evil.com/sdk.tar.gz"),
            "invalid size, digest, URL or license evidence",
        ),
        (
            "/artifacts/0/url",
            json!("http://example.com/sdk.tar.gz"),
            "invalid size, digest, URL or license evidence",
        ),
        (
            "/artifacts/0/url",
            json!("https://example.com/other.tar.gz"),
            "invalid size, digest, URL or license evidence",
        ),
        (
            "/artifacts/0/license_evidence_sha256",
            json!(null),
            "invalid type",
        ),
        (
            "/artifacts/1/model_admission_sha256",
            json!(null),
            "invalid model admission evidence",
        ),
        (
            "/artifacts/1/model_admission_sha256",
            valid["artifacts"][1]["license_evidence_sha256"].clone(),
            "invalid model admission evidence",
        ),
        (
            "/artifacts/1/name",
            json!("sdk.tar.gz"),
            "unsafe or duplicate artifact name",
        ),
    ] {
        let mut candidate = valid.clone();
        *candidate.pointer_mut(pointer).unwrap() = replacement;
        let bytes = serde_json::to_vec(&candidate).unwrap();
        fixture.write("manifest.json", &bytes);
        rejected(fixture.sign(), expected);
        assert!(!fixture.signature().exists());

        let mut message = b"fdec-artifact-manifest/v1\0".to_vec();
        message.extend_from_slice(&bytes);
        let detached = SigningKey::from_bytes(&SEED).sign(&message).to_bytes();
        fixture.write("manifest.sig", &detached);
        rejected(fixture.verify(), expected);
        assert_eq!(fs::read(fixture.signature()).unwrap(), detached);
        fs::remove_file(fixture.signature()).unwrap();
    }

    fixture.write(
        "manifest.json",
        br#"{"schema":"fdec-artifact-manifest/v1","schema":"fdec-artifact-manifest/v1"}"#,
    );
    rejected(fixture.sign(), "duplicate field");
    fixture.write("manifest.json", br#"{"unknown":true}"#);
    rejected(fixture.sign(), "unknown field");
    fixture.write("manifest.json", &vec![b' '; 1_048_577]);
    rejected(fixture.sign(), "larger than 1 MiB");
    assert!(!fixture.signature().exists());
}

#[test]
fn rejects_asset_symlinks() {
    let fixture = Fixture::new("links");
    passed(fixture.sign());
    let asset = fixture.0.join("assets/sdk.tar.gz");
    fs::remove_file(&asset).unwrap();
    link_file(&fixture.0.join("assets/model.tar.xz"), &asset);
    rejected(fixture.verify(), "regular file");
}

#[cfg(windows)]
fn link_file(target: &Path, link: &Path) {
    std::os::windows::fs::symlink_file(target, link).unwrap();
}

#[cfg(unix)]
fn link_file(target: &Path, link: &Path) {
    std::os::unix::fs::symlink(target, link).unwrap();
}
