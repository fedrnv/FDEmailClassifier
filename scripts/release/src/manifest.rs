use std::collections::HashSet;
use std::fs::{File, Metadata, symlink_metadata};
use std::io::{self, Read};
use std::path::Path;

use semver::Version;
use serde::Deserialize;
use sha2::{Digest, Sha256};

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    schema: String,
    version: String,
    platform: String,
    abi: String,
    model_format: String,
    provenance: Provenance,
    artifacts: Vec<Artifact>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Provenance {
    source_commit: String,
    build_recipe_sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Artifact {
    name: String,
    kind: Kind,
    bytes: u64,
    sha256: String,
    url: String,
    license_evidence_sha256: String,
    model_admission_sha256: Option<String>,
}

#[derive(Deserialize)]
#[serde(rename_all = "kebab-case")]
enum Kind {
    Sdk,
    Binary,
    Model,
}

pub struct Compatibility<'a> {
    pub platform: &'a str,
    pub abi: &'a str,
    pub model_format: &'a str,
}

pub fn validate(bytes: &[u8], root: &Path, expected: Compatibility<'_>) -> Result<()> {
    let manifest: Manifest = serde_json::from_slice(bytes)?;
    if manifest.schema != "fdec-artifact-manifest/v1" {
        return Err("unsupported artifact manifest schema".into());
    }
    Version::parse(&manifest.version).map_err(|_| "version must be SemVer")?;
    if !matches!(
        manifest.platform.as_str(),
        "x86_64-pc-windows-msvc"
            | "aarch64-pc-windows-msvc"
            | "x86_64-unknown-linux-gnu"
            | "aarch64-unknown-linux-gnu"
            | "x86_64-apple-darwin"
            | "aarch64-apple-darwin"
    ) || !versioned_id(&manifest.abi)
        || !versioned_id(&manifest.model_format)
    {
        return Err("invalid platform, ABI or model format".into());
    }
    if manifest.platform != expected.platform
        || manifest.abi != expected.abi
        || manifest.model_format != expected.model_format
    {
        return Err("platform, ABI or model format does not match expected compatibility".into());
    }
    if !identity(&manifest.provenance.source_commit, 40)
        || !identity(&manifest.provenance.build_recipe_sha256, 64)
    {
        return Err("invalid source commit or build recipe digest".into());
    }
    if !(1..=256).contains(&manifest.artifacts.len()) {
        return Err("the manifest must contain 1 to 256 artifacts".into());
    }
    let mut names = HashSet::new();
    for artifact in &manifest.artifacts {
        if !artifact_name(&artifact.name) || !names.insert(&artifact.name) {
            return Err("unsafe or duplicate artifact name".into());
        }
        if artifact.bytes == 0
            || !identity(&artifact.sha256, 64)
            || !public_url(&artifact.url, &artifact.name)
            || !identity(&artifact.license_evidence_sha256, 64)
        {
            return Err(format!(
                "invalid size, digest, URL or license evidence for {}",
                artifact.name
            )
            .into());
        }
        match (&artifact.kind, &artifact.model_admission_sha256) {
            (Kind::Model, Some(admission))
                if identity(admission, 64) && admission != &artifact.license_evidence_sha256 => {}
            (Kind::Sdk | Kind::Binary, None) => {}
            _ => {
                return Err(
                    format!("invalid model admission evidence for {}", artifact.name).into(),
                );
            }
        }
    }

    let metadata = symlink_metadata(root)?;
    if !metadata.is_dir() || is_link(&metadata) {
        return Err("artifact directory must be a real directory".into());
    }
    for artifact in &manifest.artifacts {
        let path = root.join(&artifact.name);
        let mut file = regular_file(&path)
            .map_err(|error| format!("cannot open artifact {}: {error}", artifact.name))?;
        if file.metadata()?.len() != artifact.bytes {
            return Err(format!("artifact size mismatch: {}", artifact.name).into());
        }
        let mut hasher = Sha256::new();
        let count = io::copy(
            &mut (&mut file).take(artifact.bytes.saturating_add(1)),
            &mut hasher,
        )?;
        if count != artifact.bytes || format!("{:x}", hasher.finalize()) != artifact.sha256 {
            return Err(format!("artifact size or SHA-256 mismatch: {}", artifact.name).into());
        }
    }
    Ok(())
}

pub fn regular_file(path: &Path) -> Result<File> {
    let metadata = symlink_metadata(path)?;
    if !metadata.is_file() || is_link(&metadata) {
        return Err("input must be a regular file, without links or reparse points".into());
    }
    let file = File::open(path)?;
    if !file.metadata()?.is_file() {
        return Err("input changed while opening".into());
    }
    Ok(file)
}

fn is_link(metadata: &Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x400;
        metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0
    }
    #[cfg(not(windows))]
    {
        metadata.file_type().is_symlink()
    }
}

fn identity(value: &str, width: usize) -> bool {
    value.len() == width
        && value
            .bytes()
            .all(|byte| matches!(byte, b'0'..=b'9' | b'a'..=b'f'))
        && value.bytes().any(|byte| byte != b'0')
}

fn versioned_id(value: &str) -> bool {
    let Some((name, version)) = value.split_once('/') else {
        return false;
    };
    (1..=48).contains(&name.len())
        && name.starts_with(|character: char| character.is_ascii_lowercase())
        && name
            .bytes()
            .all(|byte| matches!(byte, b'a'..=b'z' | b'0'..=b'9' | b'-'))
        && (1..=9).contains(&version.len())
        && !version.starts_with('0')
        && version.bytes().all(|byte| byte.is_ascii_digit())
}

fn artifact_name(value: &str) -> bool {
    let stem = value.split('.').next().unwrap_or_default();
    (1..=128).contains(&value.len())
        && value.starts_with(|character: char| {
            character.is_ascii_lowercase() || character.is_ascii_digit()
        })
        && !value.ends_with('.')
        && value
            .bytes()
            .all(|byte| matches!(byte, b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' | b'.'))
        && !matches!(stem, "con" | "prn" | "aux" | "nul")
        && !((stem.starts_with("com") || stem.starts_with("lpt"))
            && stem.len() == 4
            && stem.as_bytes()[3].is_ascii_digit())
}

fn public_url(value: &str, name: &str) -> bool {
    let Some((host, path)) = value
        .strip_prefix("https://")
        .and_then(|url| url.split_once('/'))
    else {
        return false;
    };
    let Some((_, suffix)) = host.rsplit_once('.') else {
        return false;
    };
    value.len() <= 2048
        && host.len() <= 253
        && (2..=63).contains(&suffix.len())
        && suffix.bytes().all(|byte| byte.is_ascii_lowercase())
        && !matches!(
            suffix,
            "localhost" | "local" | "internal" | "invalid" | "test" | "example" | "onion"
        )
        && host.split('.').all(|label| {
            (1..=63).contains(&label.len())
                && !label.starts_with('-')
                && !label.ends_with('-')
                && label
                    .bytes()
                    .all(|byte| matches!(byte, b'a'..=b'z' | b'0'..=b'9' | b'-'))
        })
        && path.split('/').all(|segment| {
            !matches!(segment, "" | "." | "..")
                && segment.bytes().all(|byte| {
                    byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~' | b'+')
                })
        })
        && path.rsplit('/').next() == Some(name)
}
