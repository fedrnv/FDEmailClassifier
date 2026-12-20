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

pub mod selected;

#[cfg(target_os = "linux")]
#[allow(unsafe_code)]
mod sealed;
#[cfg(target_os = "linux")]
pub use sealed::SealedSnapshot;
#[cfg(windows)]
#[allow(unsafe_code)]
mod windows_snapshot;
#[cfg(windows)]
pub use windows_snapshot::WindowsSnapshot;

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
    BudgetExceeded,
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
            Self::BudgetExceeded => "registry snapshot budget exceeded",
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
    _reservation: Arc<Reservation>,
    #[cfg(all(target_os = "linux", target_pointer_width = "64"))]
    shared: Option<sealed::SharedSnapshot>,
}

struct Budget {
    limit: usize,
    used: Mutex<usize>,
}

struct Reservation {
    budget: Arc<Budget>,
    bytes: usize,
}

impl Budget {
    fn reserve(self: &Arc<Self>, bytes: usize) -> Result<Reservation, RegistryError> {
        let mut used = self
            .used
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        let next = used
            .checked_add(bytes)
            .ok_or(RegistryError::BudgetExceeded)?;
        if next > self.limit {
            return Err(RegistryError::BudgetExceeded);
        }
        *used = next;
        Ok(Reservation {
            budget: Arc::clone(self),
            bytes,
        })
    }
}

impl Reservation {
    fn account_capacity(&mut self, capacity: usize) -> Result<(), RegistryError> {
        if capacity <= self.bytes {
            return Ok(());
        }
        let mut used = self
            .budget
            .used
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        let next = used
            .checked_add(capacity - self.bytes)
            .ok_or(RegistryError::BudgetExceeded)?;
        if next > self.budget.limit {
            return Err(RegistryError::BudgetExceeded);
        }
        *used = next;
        self.bytes = capacity;
        Ok(())
    }
}

impl Drop for Reservation {
    fn drop(&mut self) {
        let mut used = self
            .budget
            .used
            .lock()
            .unwrap_or_else(|error| error.into_inner());
        *used -= self.bytes;
    }
}

/// Bytes reserved by this registry's live and in-progress snapshots.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BudgetStatus {
    pub used_bytes: usize,
    pub limit_bytes: usize,
}

impl Snapshot {
    pub fn digest(&self) -> ModelDigest {
        self.digest
    }

    pub fn bytes(&self) -> &[u8] {
        #[cfg(all(target_os = "linux", target_pointer_width = "64"))]
        if let Some(shared) = &self.shared {
            return shared.bytes();
        }
        &self.bytes
    }

    /// Create a sealed anonymous Linux file for a local native consumer.
    /// This does not grant model-use authority or create an admission token.
    #[cfg(target_os = "linux")]
    pub fn seal_for_native(&self) -> Result<SealedSnapshot, RegistryError> {
        #[cfg(target_pointer_width = "64")]
        if let Some(shared) = &self.shared {
            return Ok(shared.protected());
        }
        sealed::seal(self)
    }

    /// Create an exclusive, delete-on-close Windows file for a native
    /// handle-based consumer. This does not grant model-use authority.
    #[cfg(windows)]
    pub fn windows_for_native(&self, directory: &Path) -> Result<WindowsSnapshot, RegistryError> {
        windows_snapshot::create(self, directory)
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
    budget: Arc<Budget>,
    origin: Arc<()>,
    state: Mutex<State>,
}

impl Registry {
    /// Bounds each snapshot and defaults the aggregate budget to three times
    /// `max_bytes`, allowing an active model, rollback model and candidate.
    /// Native contexts, sealed files and other registries are not included.
    pub fn new(cache_dir: &Path, max_bytes: usize) -> Result<Self, RegistryError> {
        Self::with_budget(cache_dir, max_bytes, max_bytes.saturating_mul(3))
    }

    /// Set explicit per-snapshot and aggregate live snapshot byte limits.
    pub fn with_budget(
        cache_dir: &Path,
        max_bytes: usize,
        total_bytes: usize,
    ) -> Result<Self, RegistryError> {
        if max_bytes == 0 || total_bytes < max_bytes {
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
            budget: Arc::new(Budget {
                limit: total_bytes,
                used: Mutex::new(0),
            }),
            origin: Arc::new(()),
            state: Mutex::new(State::default()),
        })
    }

    pub fn budget_status(&self) -> Result<BudgetStatus, RegistryError> {
        let used = self
            .budget
            .used
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        Ok(BudgetStatus {
            used_bytes: *used,
            limit_bytes: self.budget.limit,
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
        self.prepare_with_extension(expected, "gguf")
    }

    fn prepare_with_extension(
        &self,
        expected: ModelDigest,
        extension: &'static str,
    ) -> Result<Candidate, RegistryError> {
        self.prepare_with_storage(expected, extension, false)
    }

    fn prepare_with_storage(
        &self,
        expected: ModelDigest,
        extension: &'static str,
        shared: bool,
    ) -> Result<Candidate, RegistryError> {
        self.prepare_with_storage_and_size(expected, extension, shared, None)
    }

    fn prepare_with_storage_and_size(
        &self,
        expected: ModelDigest,
        extension: &'static str,
        shared: bool,
        expected_size: Option<u64>,
    ) -> Result<Candidate, RegistryError> {
        if shared && extension != "gguf" {
            return Err(RegistryError::InvalidConfiguration);
        }
        #[cfg(not(all(target_os = "linux", target_pointer_width = "64")))]
        if shared {
            return Err(RegistryError::UnsupportedPlatform);
        }
        let path = self.root.join(format!("{}.{extension}", expected.to_hex()));
        let file = open_cache_file(&path)?;
        let metadata = file.metadata().map_err(|_| RegistryError::Unavailable)?;
        if !metadata.is_file() || is_reparse_point(&metadata) {
            return Err(RegistryError::InvalidFile);
        }
        if metadata.len() > self.max_bytes as u64 {
            return Err(RegistryError::TooLarge);
        }
        if expected_size.is_some_and(|size| size != metadata.len()) {
            return Err(RegistryError::ValidationRejected);
        }
        let length = usize::try_from(metadata.len()).map_err(|_| RegistryError::TooLarge)?;
        #[cfg(all(target_os = "linux", target_pointer_width = "64"))]
        let snapshot = if shared {
            sealed::read_shared(file, length, expected, &self.budget)?
        } else {
            read_snapshot(file, length, expected, &self.budget)?
        };
        #[cfg(not(all(target_os = "linux", target_pointer_width = "64")))]
        let snapshot = read_snapshot(file, length, expected, &self.budget)?;
        Ok(Candidate {
            origin: Arc::clone(&self.origin),
            snapshot: Arc::new(snapshot),
        })
    }

    // Verify an omitted model without keeping its bytes or a file handle.
    // This is a point-in-time integrity check, not an immutable snapshot.
    fn verify_unretained_model(
        &self,
        expected: ModelDigest,
        expected_size: u64,
    ) -> Result<(), RegistryError> {
        let path = self.root.join(format!("{}.gguf", expected.to_hex()));
        let file = open_cache_file(&path)?;
        let metadata = file.metadata().map_err(|_| RegistryError::Unavailable)?;
        if !metadata.is_file() || is_reparse_point(&metadata) || metadata.len() == 0 {
            return Err(RegistryError::InvalidFile);
        }
        if metadata.len() > self.max_bytes as u64 {
            return Err(RegistryError::TooLarge);
        }
        if metadata.len() != expected_size {
            return Err(RegistryError::ValidationRejected);
        }
        verify_stream(file, metadata.len(), expected)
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

fn verify_stream<R: Read>(
    mut source: R,
    length: u64,
    expected: ModelDigest,
) -> Result<(), RegistryError> {
    let mut hasher = Sha256::new();
    let mut total = 0u64;
    let mut chunk = [0u8; 65536];
    loop {
        let count = match source.read(&mut chunk) {
            Ok(count) => count,
            Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
            Err(_) => return Err(RegistryError::Unavailable),
        };
        if count == 0 {
            break;
        }
        total = total
            .checked_add(count as u64)
            .filter(|&value| value <= length)
            .ok_or(RegistryError::InvalidFile)?;
        hasher.update(&chunk[..count]);
    }
    if total != length {
        return Err(RegistryError::InvalidFile);
    }
    let actual: [u8; 32] = hasher.finalize().into();
    if actual != expected.0 {
        return Err(RegistryError::IntegrityMismatch);
    }
    Ok(())
}

fn read_snapshot<R: Read>(
    mut source: R,
    length: usize,
    expected: ModelDigest,
    budget: &Arc<Budget>,
) -> Result<Snapshot, RegistryError> {
    if length == 0 {
        return Err(RegistryError::InvalidFile);
    }
    let mut reservation = budget.reserve(length)?;
    let mut data = Vec::new();
    data.try_reserve_exact(length)
        .map_err(|_| RegistryError::ResourceExhausted)?;
    reservation.account_capacity(data.capacity())?;
    let mut hasher = Sha256::new();
    let mut chunk = [0u8; 65536];
    loop {
        let count = match source.read(&mut chunk) {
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
            .is_none_or(|size| size > length)
        {
            return Err(RegistryError::InvalidFile);
        }
        data.extend_from_slice(&chunk[..count]);
        hasher.update(&chunk[..count]);
    }
    if data.len() != length {
        return Err(RegistryError::InvalidFile);
    }
    let actual: [u8; 32] = hasher.finalize().into();
    if actual != expected.0 {
        return Err(RegistryError::IntegrityMismatch);
    }
    Ok(Snapshot {
        digest: expected,
        bytes: data,
        _reservation: Arc::new(reservation),
        #[cfg(all(target_os = "linux", target_pointer_width = "64"))]
        shared: None,
    })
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
