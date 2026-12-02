//! Offline, content-addressed snapshots and atomic in-process model selection.
//!
//! A matching checksum is not evidence of use rights, consent or model
//! compatibility. This module does not issue inference admission tokens.

use sha2::{Digest as _, Sha256};
use std::fmt;
use std::fs::File;
#[cfg(any(target_os = "linux", windows))]
use std::fs::OpenOptions;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

#[cfg(target_os = "linux")]
#[allow(unsafe_code)]
mod sealed;
#[cfg(target_os = "linux")]
pub use sealed::SealedSnapshot;

/// A lowercase SHA-256 identity. Its text form is also the cache filename stem.
#[derive(Clone, Copy, Eq, PartialEq)]
pub struct ModelDigest([u8; 32]);

impl ModelDigest {
    pub fn parse(text: &str) -> Result<Self, RegistryError> {
        fn nibble(value: u8) -> Option<u8> {
            match value {
                b'0'..=b'9' => Some(value - b'0'),
                b'a'..=b'f' => Some(value - b'a' + 10),
                _ => None,
            }
        }
        if text.len() != 64 {
            return Err(RegistryError::InvalidDigest);
        }
        let mut bytes = [0; 32];
        for (index, pair) in text.as_bytes().as_chunks::<2>().0.iter().enumerate() {
            bytes[index] = (nibble(pair[0]).ok_or(RegistryError::InvalidDigest)? << 4)
                | nibble(pair[1]).ok_or(RegistryError::InvalidDigest)?;
        }
        Ok(Self(bytes))
    }

    pub fn to_hex(self) -> String {
        use std::fmt::Write as _;
        let mut output = String::with_capacity(64);
        for byte in self.0 {
            write!(&mut output, "{byte:02x}").expect("writing to String cannot fail");
        }
        output
    }
}

/// Errors deliberately omit local paths, model contents and caller diagnostics.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RegistryError {
    InvalidDigest,
    InvalidConfiguration,
    Unavailable,
    InvalidFile,
    TooLarge,
    IntegrityMismatch,
    ResourceExhausted,
    UnsupportedPlatform,
    WrongRegistry,
    ValidationRejected,
    Conflict,
    NoPrevious,
    RevisionExhausted,
    StateUnavailable,
}

impl fmt::Display for RegistryError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::InvalidDigest => "invalid model digest",
            Self::InvalidConfiguration => "invalid registry configuration",
            Self::Unavailable => "model cache unavailable",
            Self::InvalidFile => "invalid model cache file",
            Self::TooLarge => "model exceeds configured size limit",
            Self::IntegrityMismatch => "model integrity mismatch",
            Self::ResourceExhausted => "model snapshot allocation failed",
            Self::UnsupportedPlatform => "model cache platform unsupported",
            Self::WrongRegistry => "candidate belongs to another registry",
            Self::ValidationRejected => "model candidate rejected",
            Self::Conflict => "model selection changed",
            Self::NoPrevious => "no previous model selection",
            Self::RevisionExhausted => "model selection revision exhausted",
            Self::StateUnavailable => "model registry state unavailable",
        })
    }
}

impl std::error::Error for RegistryError {}

/// Immutable bytes verified against their expected identity. No contents are logged.
pub struct Snapshot {
    digest: ModelDigest,
    bytes: Vec<u8>,
}

impl Snapshot {
    pub fn digest(&self) -> ModelDigest {
        self.digest
    }

    pub fn bytes(&self) -> &[u8] {
        &self.bytes
    }

    /// Create a sealed anonymous Linux file for a local native consumer.
    /// This does not grant model-use authority or create an admission token.
    #[cfg(target_os = "linux")]
    pub fn seal_for_native(&self) -> Result<SealedSnapshot, RegistryError> {
        sealed::seal(self)
    }
}

/// A verified snapshot belonging to exactly one registry; callers cannot forge it.
pub struct Candidate {
    origin: Arc<()>,
    snapshot: Arc<Snapshot>,
}

/// A stable view. Holding it keeps the selected immutable bytes alive across swaps.
#[derive(Clone)]
pub struct View {
    revision: u64,
    snapshot: Option<Arc<Snapshot>>,
}

impl View {
    pub fn revision(&self) -> u64 {
        self.revision
    }

    pub fn snapshot(&self) -> Option<&Snapshot> {
        self.snapshot.as_deref()
    }
}

#[derive(Default)]
struct State {
    revision: u64,
    active: Option<Arc<Snapshot>>,
    previous: Option<Arc<Snapshot>>,
}

/// A caller-configured local cache. No model is downloaded or approved here.
pub struct Registry {
    root: PathBuf,
    max_bytes: usize,
    origin: Arc<()>,
    state: Mutex<State>,
}

impl Registry {
    /// `max_bytes` bounds model bytes read into a snapshot, not total process RSS.
    pub fn new(cache_dir: &Path, max_bytes: usize) -> Result<Self, RegistryError> {
        if max_bytes == 0 {
            return Err(RegistryError::InvalidConfiguration);
        }
        let root = cache_dir
            .canonicalize()
            .map_err(|_| RegistryError::Unavailable)?;
        if !root.is_dir() {
            return Err(RegistryError::InvalidConfiguration);
        }
        Ok(Self {
            root,
            max_bytes,
            origin: Arc::new(()),
            state: Mutex::new(State::default()),
        })
    }

    pub fn view(&self) -> Result<View, RegistryError> {
        let state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        Ok(View {
            revision: state.revision,
            snapshot: state.active.clone(),
        })
    }

    /// Read `<sha256>.gguf` from the local cache into an immutable snapshot.
    /// The caller must obtain `expected` from an independently trusted source.
    pub fn prepare(&self, expected: ModelDigest) -> Result<Candidate, RegistryError> {
        let path = self.root.join(format!("{}.gguf", expected.to_hex()));
        let mut file = open_cache_file(&path)?;
        let metadata = file.metadata().map_err(|_| RegistryError::Unavailable)?;
        if !metadata.is_file() || is_reparse_point(&metadata) {
            return Err(RegistryError::InvalidFile);
        }
        if metadata.len() > self.max_bytes as u64 {
            return Err(RegistryError::TooLarge);
        }
        let mut data = Vec::new();
        let mut hasher = Sha256::new();
        let mut chunk = [0u8; 65536];
        loop {
            let count = match file.read(&mut chunk) {
                Ok(count) => count,
                Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
                Err(_) => return Err(RegistryError::Unavailable),
            };
            if count == 0 {
                break;
            }
            if data
                .len()
                .checked_add(count)
                .is_none_or(|length| length > self.max_bytes)
            {
                return Err(RegistryError::TooLarge);
            }
            data.try_reserve(count)
                .map_err(|_| RegistryError::ResourceExhausted)?;
            data.extend_from_slice(&chunk[..count]);
            hasher.update(&chunk[..count]);
        }
        if data.is_empty() {
            return Err(RegistryError::InvalidFile);
        }
        let actual: [u8; 32] = hasher.finalize().into();
        if actual != expected.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(Candidate {
            origin: Arc::clone(&self.origin),
            snapshot: Arc::new(Snapshot {
                digest: expected,
                bytes: data,
            }),
        })
    }

    /// Atomically select a prepared candidate if the revision is still current.
    /// The validator must check the caller's independent compatibility and rights
    /// requirements; a checksum or `true` alone is not model admission.
    pub fn activate<F>(
        &self,
        candidate: Candidate,
        expected_revision: u64,
        validate: F,
    ) -> Result<u64, RegistryError>
    where
        F: FnOnce(&Snapshot) -> bool,
    {
        if !Arc::ptr_eq(&candidate.origin, &self.origin) {
            return Err(RegistryError::WrongRegistry);
        }
        {
            let state = self
                .state
                .lock()
                .map_err(|_| RegistryError::StateUnavailable)?;
            if state.revision != expected_revision {
                return Err(RegistryError::Conflict);
            }
        }
        if !validate(&candidate.snapshot) {
            return Err(RegistryError::ValidationRejected);
        }
        let mut state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        if state.revision != expected_revision {
            return Err(RegistryError::Conflict);
        }
        let revision = state
            .revision
            .checked_add(1)
            .ok_or(RegistryError::RevisionExhausted)?;
        state.previous = state.active.replace(candidate.snapshot);
        state.revision = revision;
        Ok(revision)
    }

    /// Swap the current and previous snapshots, preserving held views.
    pub fn rollback(&self, expected_revision: u64) -> Result<u64, RegistryError> {
        let mut state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        if state.revision != expected_revision {
            return Err(RegistryError::Conflict);
        }
        if state.previous.is_none() {
            return Err(RegistryError::NoPrevious);
        }
        let revision = state
            .revision
            .checked_add(1)
            .ok_or(RegistryError::RevisionExhausted)?;
        let previous = state.previous.take().expect("previous snapshot checked");
        state.previous = state.active.replace(previous);
        state.revision = revision;
        Ok(revision)
    }
}

#[cfg(target_os = "linux")]
fn open_cache_file(path: &Path) -> Result<File, RegistryError> {
    use std::os::unix::fs::OpenOptionsExt;
    // O_NOFOLLOW rejects final symlinks; O_NONBLOCK prevents waiting on a FIFO.
    OpenOptions::new()
        .read(true)
        .custom_flags(0x0002_0800)
        .open(path)
        .map_err(|_| RegistryError::Unavailable)
}

#[cfg(windows)]
fn open_cache_file(path: &Path) -> Result<File, RegistryError> {
    use std::os::windows::fs::OpenOptionsExt;
    // Open the reparse point itself, so it can be rejected without following it.
    OpenOptions::new()
        .read(true)
        .custom_flags(0x0020_0000)
        .open(path)
        .map_err(|_| RegistryError::Unavailable)
}

#[cfg(not(any(target_os = "linux", windows)))]
fn open_cache_file(_path: &Path) -> Result<File, RegistryError> {
    Err(RegistryError::UnsupportedPlatform)
}

#[cfg(windows)]
fn is_reparse_point(metadata: &std::fs::Metadata) -> bool {
    use std::os::windows::fs::MetadataExt;
    metadata.file_attributes() & 0x400 != 0
}

#[cfg(not(windows))]
fn is_reparse_point(_metadata: &std::fs::Metadata) -> bool {
    false
}

#[cfg(test)]
mod tests;
