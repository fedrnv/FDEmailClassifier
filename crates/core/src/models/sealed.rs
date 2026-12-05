//! Narrow Linux-only file descriptor and sealing boundary.
#[cfg(target_pointer_width = "64")]
use super::Budget;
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
    _reservation: Arc<Reservation>,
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
            _reservation: Arc::new(reservation),
        }),
        path,
        digest: snapshot.digest,
    })
}

// The mapping is read-only and the underlying file is sealed before mapping.
// It is unmapped before its retained sealed file is released.
#[cfg(target_pointer_width = "64")]
pub(super) struct SharedSnapshot {
    mapping: ReadOnlyMapping,
    protected: SealedSnapshot,
}

#[cfg(target_pointer_width = "64")]
struct ReadOnlyMapping {
    address: std::ptr::NonNull<u8>,
    length: usize,
}

// The sealed file cannot be modified or resized, and the mapping is read-only.
#[cfg(target_pointer_width = "64")]
unsafe impl Send for ReadOnlyMapping {}
#[cfg(target_pointer_width = "64")]
unsafe impl Sync for ReadOnlyMapping {}

#[cfg(target_pointer_width = "64")]
unsafe extern "C" {
    fn mmap(
        address: *mut std::ffi::c_void,
        length: usize,
        protection: c_int,
        flags: c_int,
        fd: c_int,
        offset: i64,
    ) -> *mut std::ffi::c_void;
    fn munmap(address: *mut std::ffi::c_void, length: usize) -> c_int;
}

#[cfg(target_pointer_width = "64")]
impl Drop for ReadOnlyMapping {
    fn drop(&mut self) {
        // address and length are the exact successful mmap result, owned here.
        unsafe { munmap(self.address.as_ptr().cast(), self.length) };
    }
}

#[cfg(target_pointer_width = "64")]
impl SharedSnapshot {
    pub(super) fn bytes(&self) -> &[u8] {
        // The entire range is mapped read-only, sealed against writes and
        // truncation, and remains mapped for the lifetime of this borrow.
        unsafe { std::slice::from_raw_parts(self.mapping.address.as_ptr(), self.mapping.length) }
    }

    pub(super) fn protected(&self) -> SealedSnapshot {
        SealedSnapshot {
            _lease: Arc::clone(&self.protected._lease),
            path: self.protected.path.clone(),
            digest: self.protected.digest,
        }
    }
}

/// Stream, seal, then hash the actual sealed file before making it available.
#[cfg(target_pointer_width = "64")]
pub(super) fn read_shared<R: std::io::Read>(
    mut source: R,
    length: usize,
    expected: ModelDigest,
    budget: &Arc<Budget>,
) -> Result<Snapshot, RegistryError> {
    use sha2::{Digest, Sha256};
    use std::os::unix::fs::FileExt;
    if length == 0 || length > isize::MAX as usize {
        return Err(RegistryError::InvalidFile);
    }
    let reservation = Arc::new(budget.reserve(length)?);
    let fd = unsafe { memfd_create(c"fdec-model".as_ptr(), MFD_CLOEXEC | MFD_ALLOW_SEALING) };
    if fd < 0 {
        return Err(RegistryError::ResourceExhausted);
    }
    let mut file = unsafe { File::from_raw_fd(fd) };
    let mut buffer = [0u8; 65536];
    let mut total = 0usize;
    loop {
        let count = match source.read(&mut buffer) {
            Ok(count) => count,
            Err(error) if error.kind() == std::io::ErrorKind::Interrupted => continue,
            Err(_) => return Err(RegistryError::Unavailable),
        };
        if count == 0 {
            break;
        }
        total = total
            .checked_add(count)
            .filter(|size| *size <= length)
            .ok_or(RegistryError::InvalidFile)?;
        file.write_all(&buffer[..count])
            .map_err(|_| RegistryError::ResourceExhausted)?;
    }
    if total != length {
        return Err(RegistryError::InvalidFile);
    }
    if unsafe { fcntl(file.as_raw_fd(), F_ADD_SEALS, REQUIRED_SEALS) } != 0 {
        return Err(RegistryError::Unavailable);
    }
    let seals = unsafe { fcntl(file.as_raw_fd(), F_GET_SEALS) };
    if seals < 0
        || seals & REQUIRED_SEALS != REQUIRED_SEALS
        || file
            .metadata()
            .map_err(|_| RegistryError::Unavailable)?
            .len()
            != length as u64
    {
        return Err(RegistryError::Unavailable);
    }
    let mut hasher = Sha256::new();
    let mut offset = 0usize;
    while offset < length {
        let wanted = (length - offset).min(buffer.len());
        let count = match file.read_at(&mut buffer[..wanted], offset as u64) {
            Ok(count) => count,
            Err(error) if error.kind() == std::io::ErrorKind::Interrupted => continue,
            Err(_) => return Err(RegistryError::Unavailable),
        };
        if count == 0 {
            return Err(RegistryError::InvalidFile);
        }
        hasher.update(&buffer[..count]);
        offset += count;
    }
    let actual: [u8; 32] = hasher.finalize().into();
    if actual != expected.0 {
        return Err(RegistryError::IntegrityMismatch);
    }
    // PROT_READ and MAP_SHARED; the file is sealed and length is nonzero.
    let raw = unsafe { mmap(std::ptr::null_mut(), length, 1, 1, file.as_raw_fd(), 0) };
    if raw as isize == -1 {
        return Err(RegistryError::ResourceExhausted);
    }
    let Some(address) = std::ptr::NonNull::new(raw.cast::<u8>()) else {
        unsafe { munmap(raw, length) };
        return Err(RegistryError::ResourceExhausted);
    };
    let path = PathBuf::from(format!("/proc/self/fd/{}", file.as_raw_fd()));
    let protected = SealedSnapshot {
        _lease: Arc::new(SealedLease {
            _file: file,
            _reservation: Arc::clone(&reservation),
        }),
        path,
        digest: expected,
    };
    Ok(Snapshot {
        digest: expected,
        bytes: Vec::new(),
        _reservation: reservation,
        shared: Some(SharedSnapshot {
            mapping: ReadOnlyMapping { address, length },
            protected,
        }),
    })
}
