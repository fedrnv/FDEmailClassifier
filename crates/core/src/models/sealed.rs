//! Narrow Linux-only file descriptor and sealing boundary.
use super::{ModelDigest, RegistryError, Reservation, Snapshot};
use std::ffi::{c_char, c_int};
use std::fs::File;
use std::io::Write;
use std::os::fd::{AsRawFd, FromRawFd};
use std::path::{Path, PathBuf};
use std::sync::Arc;

unsafe extern "C" {
    fn memfd_create(name: *const c_char, flags: u32) -> c_int;
    fn fcntl(fd: c_int, command: c_int, ...) -> c_int;
}

const MFD_CLOEXEC: u32 = 0x0001;
const MFD_ALLOW_SEALING: u32 = 0x0002;
const F_ADD_SEALS: c_int = 1033;
const F_GET_SEALS: c_int = 1034;
const REQUIRED_SEALS: c_int = 0x000f;

/// A sealed file stays usable only while this value or its internal lease lives.
/// It proves byte immutability, not model rights or compatibility.
pub struct SealedSnapshot {
    pub(crate) _lease: Arc<SealedLease>,
    pub(crate) path: PathBuf,
    digest: ModelDigest,
}

/// The descriptor is closed before the copy's reservation is released.
pub(crate) struct SealedLease {
    _file: File,
    _reservation: Reservation,
}

impl crate::inference::ModelLease for SealedLease {
    #[cfg(feature = "llama-cpp")]
    fn file(&self) -> &File {
        &self._file
    }
}

impl SealedSnapshot {
    pub fn digest(&self) -> ModelDigest {
        self.digest
    }
    pub fn path(&self) -> &Path {
        &self.path
    }
}

pub(super) fn seal(snapshot: &Snapshot) -> Result<SealedSnapshot, RegistryError> {
    let reservation = snapshot._reservation.budget.reserve(snapshot.bytes.len())?;
    // The static string is NUL terminated. A successful call yields a new
    // owned descriptor that is transferred exactly once into File.
    let fd = unsafe { memfd_create(c"fdec-model".as_ptr(), MFD_CLOEXEC | MFD_ALLOW_SEALING) };
    if fd < 0 {
        return Err(RegistryError::ResourceExhausted);
    }
    let mut file = unsafe { File::from_raw_fd(fd) };
    file.write_all(&snapshot.bytes)
        .map_err(|_| RegistryError::ResourceExhausted)?;
    // With no writable mappings, these seals prohibit mutation, resizing and
    // any subsequent change to the seal set, including through other handles.
    if unsafe { fcntl(file.as_raw_fd(), F_ADD_SEALS, REQUIRED_SEALS) } != 0 {
        return Err(RegistryError::Unavailable);
    }
    let seals = unsafe { fcntl(file.as_raw_fd(), F_GET_SEALS) };
    if seals < 0 || seals & REQUIRED_SEALS != REQUIRED_SEALS {
        return Err(RegistryError::Unavailable);
    }
    let path = PathBuf::from(format!("/proc/self/fd/{}", file.as_raw_fd()));
    Ok(SealedSnapshot {
        _lease: Arc::new(SealedLease {
            _file: file,
            _reservation: reservation,
        }),
        path,
        digest: snapshot.digest,
    })
}
