//! Windows exclusive, delete-on-close native file-handle boundary.
//! It does not construct an inference-admission token.
use super::{ModelDigest, RegistryError, Reservation, Snapshot};
use sha2::{Digest, Sha256};
use std::ffi::c_void;
use std::fs::File;
use std::io::{Read, Seek, SeekFrom, Write};
use std::os::windows::ffi::{OsStrExt, OsStringExt};
use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
use std::path::{Component, Path, Prefix};
use std::ptr;
use std::sync::Arc;
#[cfg(feature = "llama-cpp")]
use std::sync::atomic::AtomicBool;

type Handle = *mut c_void;
const GENERIC_READ: u32 = 0x8000_0000;
const GENERIC_WRITE: u32 = 0x4000_0000;
const DELETE: u32 = 0x0001_0000;
const CREATE_NEW: u32 = 1;
const FILE_ATTRIBUTE_NORMAL: u32 = 0x0000_0080;
const FILE_FLAG_DELETE_ON_CLOSE: u32 = 0x0400_0000;
const FILE_FLAG_OPEN_REPARSE_POINT: u32 = 0x0020_0000;
const TOKEN_QUERY: u32 = 0x0008;
const DRIVE_FIXED: u32 = 3;

#[repr(C)]
struct SecurityAttributes {
    length: u32,
    descriptor: *mut c_void,
    inherit: i32,
}
#[repr(C)]
struct SidAndAttributes {
    sid: *mut c_void,
    attributes: u32,
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetCurrentProcess() -> Handle;
    fn DuplicateHandle(
        source_process: Handle,
        source: Handle,
        target_process: Handle,
        target: *mut Handle,
        access: u32,
        inherit: i32,
        options: u32,
    ) -> i32;
    fn CreateFileW(
        path: *const u16,
        access: u32,
        share: u32,
        attributes: *const SecurityAttributes,
        disposition: u32,
        flags: u32,
        template: Handle,
    ) -> Handle;
    fn GetDriveTypeW(root: *const u16) -> u32;
    fn GetFinalPathNameByHandleW(file: Handle, path: *mut u16, length: u32, flags: u32) -> u32;
    fn GetVolumeInformationByHandleW(
        file: Handle,
        volume: *mut u16,
        volume_size: u32,
        serial: *mut u32,
        max_component: *mut u32,
        flags: *mut u32,
        filesystem: *mut u16,
        filesystem_size: u32,
    ) -> i32;
    fn LocalFree(memory: Handle) -> Handle;
}
#[link(name = "advapi32")]
unsafe extern "system" {
    fn OpenProcessToken(process: Handle, access: u32, token: *mut Handle) -> i32;
    fn GetTokenInformation(
        token: Handle,
        class: u32,
        data: *mut c_void,
        length: u32,
        required: *mut u32,
    ) -> i32;
    fn ConvertSidToStringSidW(sid: *mut c_void, text: *mut *mut u16) -> i32;
    fn ConvertStringSecurityDescriptorToSecurityDescriptorW(
        text: *const u16,
        revision: u32,
        descriptor: *mut *mut c_void,
        size: *mut u32,
    ) -> i32;
}
#[link(name = "bcrypt")]
unsafe extern "system" {
    fn BCryptGenRandom(algorithm: Handle, buffer: *mut u8, length: u32, flags: u32) -> i32;
}

struct LocalAllocation(*mut c_void);
impl Drop for LocalAllocation {
    fn drop(&mut self) {
        if !self.0.is_null() {
            unsafe { LocalFree(self.0) };
        }
    }
}

fn wide(text: &std::ffi::OsStr) -> Vec<u16> {
    text.encode_wide().chain(std::iter::once(0)).collect()
}

// The protected DACL admits only the current user and LocalSystem. It is
// applied atomically at CREATE_NEW, not after private bytes are written.
fn private_descriptor() -> Result<LocalAllocation, RegistryError> {
    let mut raw_token: Handle = ptr::null_mut();
    if unsafe { OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &mut raw_token) } == 0 {
        return Err(RegistryError::Unavailable);
    }
    let token = unsafe { OwnedHandle::from_raw_handle(raw_token) };
    let mut required = 0u32;
    unsafe { GetTokenInformation(token.as_raw_handle(), 1, ptr::null_mut(), 0, &mut required) };
    if required == 0 || required > 65536 {
        return Err(RegistryError::Unavailable);
    }
    // usize alignment is sufficient for TOKEN_USER's SID pointer.
    let words = (required as usize).div_ceil(std::mem::size_of::<usize>());
    let mut data = vec![0usize; words];
    if unsafe {
        GetTokenInformation(
            token.as_raw_handle(),
            1,
            data.as_mut_ptr().cast(),
            required,
            &mut required,
        )
    } == 0
    {
        return Err(RegistryError::Unavailable);
    }
    let user = unsafe { &*data.as_ptr().cast::<SidAndAttributes>() };
    let mut sid_text: *mut u16 = ptr::null_mut();
    if user.sid.is_null()
        || unsafe { ConvertSidToStringSidW(user.sid, &mut sid_text) } == 0
        || sid_text.is_null()
    {
        return Err(RegistryError::Unavailable);
    }
    let sid_allocation = LocalAllocation(sid_text.cast());
    let mut sid_len = 0usize;
    while sid_len < 184 && unsafe { *sid_text.add(sid_len) } != 0 {
        sid_len += 1;
    }
    if sid_len == 184 {
        return Err(RegistryError::Unavailable);
    }
    let sid = String::from_utf16(unsafe { std::slice::from_raw_parts(sid_text, sid_len) })
        .map_err(|_| RegistryError::Unavailable)?;
    drop(sid_allocation);
    let sddl: Vec<u16> = format!("D:P(A;;FA;;;{sid})(A;;FA;;;SY)")
        .encode_utf16()
        .chain(std::iter::once(0))
        .collect();
    let mut descriptor = ptr::null_mut();
    if unsafe {
        ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl.as_ptr(),
            1,
            &mut descriptor,
            ptr::null_mut(),
        )
    } == 0
        || descriptor.is_null()
    {
        return Err(RegistryError::Unavailable);
    }
    Ok(LocalAllocation(descriptor))
}

fn require_fixed_drive(path: &Path) -> Result<(), RegistryError> {
    let letter = match path.components().next() {
        Some(Component::Prefix(prefix)) => match prefix.kind() {
            Prefix::Disk(letter) | Prefix::VerbatimDisk(letter) => letter,
            _ => return Err(RegistryError::UnsupportedPlatform),
        },
        _ => return Err(RegistryError::UnsupportedPlatform),
    };
    let root = [u16::from(letter), u16::from(b':'), u16::from(b'\\'), 0];
    if unsafe { GetDriveTypeW(root.as_ptr()) } != DRIVE_FIXED {
        return Err(RegistryError::UnsupportedPlatform);
    }
    Ok(())
}

fn fixed_local_root(directory: &Path) -> Result<std::path::PathBuf, RegistryError> {
    let directory = directory
        .canonicalize()
        .map_err(|_| RegistryError::Unavailable)?;
    if !directory.is_dir() {
        return Err(RegistryError::InvalidConfiguration);
    }
    require_fixed_drive(&directory)?;
    Ok(directory)
}

fn verify_ntfs(file: &File) -> Result<(), RegistryError> {
    // Recheck the opened object itself before writing, in case an ancestor
    // junction changed after the caller's directory was canonicalized.
    let mut resolved = vec![0u16; 32768];
    let length = unsafe {
        GetFinalPathNameByHandleW(
            file.as_raw_handle(),
            resolved.as_mut_ptr(),
            resolved.len() as u32,
            0,
        )
    } as usize;
    if length == 0 || length >= resolved.len() {
        return Err(RegistryError::UnsupportedPlatform);
    }
    let actual = std::ffi::OsString::from_wide(&resolved[..length]);
    require_fixed_drive(Path::new(&actual))?;
    let mut name = [0u16; 32];
    if unsafe {
        GetVolumeInformationByHandleW(
            file.as_raw_handle(),
            ptr::null_mut(),
            0,
            ptr::null_mut(),
            ptr::null_mut(),
            ptr::null_mut(),
            name.as_mut_ptr(),
            name.len() as u32,
        )
    } == 0
    {
        return Err(RegistryError::UnsupportedPlatform);
    }
    let end = name
        .iter()
        .position(|c| *c == 0)
        .ok_or(RegistryError::UnsupportedPlatform)?;
    if name[..end] != ['N' as u16, 'T' as u16, 'F' as u16, 'S' as u16] {
        return Err(RegistryError::UnsupportedPlatform);
    }
    Ok(())
}

/// Exclusive read-only handle; no path or writable handle is exposed.
/// The NTFS file disappears after the last duplicate is closed, including on
/// process termination. This is not model admission or a native model itself.
pub struct WindowsSnapshot {
    pub(crate) _lease: Arc<WindowsLease>,
    digest: ModelDigest,
    len: usize,
    #[cfg(test)]
    pub(super) path: std::path::PathBuf,
}

/// File closes before its staged-byte reservation is released.
pub(crate) struct WindowsLease {
    pub(crate) _file: File,
    #[cfg(feature = "llama-cpp")]
    pub(crate) in_use: AtomicBool,
    _disk_reservation: Reservation,
}
impl WindowsSnapshot {
    pub fn digest(&self) -> ModelDigest {
        self.digest
    }
    pub fn len(&self) -> usize {
        self.len
    }
    pub fn is_empty(&self) -> bool {
        self.len == 0
    }
}

pub(super) fn create(
    snapshot: &Snapshot,
    directory: &Path,
) -> Result<WindowsSnapshot, RegistryError> {
    let directory = fixed_local_root(directory)?;
    let descriptor = private_descriptor()?;
    // Account for staged disk bytes alongside retained in-memory snapshots.
    // The reservation remains attached to every native lease clone.
    let disk_reservation = snapshot._reservation.budget.reserve(snapshot.bytes.len())?;
    let attributes = SecurityAttributes {
        length: std::mem::size_of::<SecurityAttributes>() as u32,
        descriptor: descriptor.0,
        inherit: 0,
    };
    for _ in 0..16 {
        let mut random = [0u8; 16];
        if unsafe { BCryptGenRandom(ptr::null_mut(), random.as_mut_ptr(), random.len() as u32, 2) }
            != 0
        {
            return Err(RegistryError::ResourceExhausted);
        }
        let suffix: String = random.iter().map(|byte| format!("{byte:02x}")).collect();
        let path = directory.join(format!("fdec-{suffix}.tmp"));
        let name = wide(path.as_os_str());
        let raw = unsafe {
            CreateFileW(
                name.as_ptr(),
                GENERIC_READ | GENERIC_WRITE | DELETE,
                0,
                &attributes,
                CREATE_NEW,
                FILE_ATTRIBUTE_NORMAL | FILE_FLAG_DELETE_ON_CLOSE | FILE_FLAG_OPEN_REPARSE_POINT,
                ptr::null_mut(),
            )
        };
        if raw as isize == -1 {
            if std::io::Error::last_os_error().kind() == std::io::ErrorKind::AlreadyExists {
                continue;
            }
            return Err(RegistryError::Unavailable);
        }
        // Ownership transfers once; any later error closes and deletes this new file.
        let mut writer = unsafe { File::from_raw_handle(raw) };
        verify_ntfs(&writer)?;
        writer
            .write_all(&snapshot.bytes)
            .map_err(|_| RegistryError::ResourceExhausted)?;
        writer.sync_all().map_err(|_| RegistryError::Unavailable)?;
        writer
            .seek(SeekFrom::Start(0))
            .map_err(|_| RegistryError::Unavailable)?;
        let mut hasher = Sha256::new();
        let mut buf = [0u8; 65536];
        loop {
            let count = writer
                .read(&mut buf)
                .map_err(|_| RegistryError::Unavailable)?;
            if count == 0 {
                break;
            }
            hasher.update(&buf[..count]);
        }
        let actual: [u8; 32] = hasher.finalize().into();
        if actual != snapshot.digest.0
            || writer
                .metadata()
                .map_err(|_| RegistryError::Unavailable)?
                .len()
                != snapshot.bytes.len() as u64
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        writer
            .seek(SeekFrom::Start(0))
            .map_err(|_| RegistryError::Unavailable)?;
        let mut readonly: Handle = ptr::null_mut();
        if unsafe {
            DuplicateHandle(
                GetCurrentProcess(),
                writer.as_raw_handle(),
                GetCurrentProcess(),
                &mut readonly,
                GENERIC_READ,
                0,
                0,
            )
        } == 0
            || readonly.is_null()
        {
            return Err(RegistryError::Unavailable);
        }
        let readonly = unsafe { File::from_raw_handle(readonly) };
        drop(writer);
        return Ok(WindowsSnapshot {
            _lease: Arc::new(WindowsLease {
                _file: readonly,
                #[cfg(feature = "llama-cpp")]
                in_use: AtomicBool::new(false),
                _disk_reservation: disk_reservation,
            }),
            digest: snapshot.digest,
            len: snapshot.bytes.len(),
            #[cfg(test)]
            path,
        });
    }
    Err(RegistryError::ResourceExhausted)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::models::{Budget, read_snapshot};
    use std::os::windows::io::IntoRawHandle;
    use std::sync::Mutex;

    #[link(name = "ucrt")]
    unsafe extern "C" {
        fn _open_osfhandle(handle: isize, flags: i32) -> i32;
        fn _fdopen(fd: i32, mode: *const i8) -> *mut c_void;
        fn _close(fd: i32) -> i32;
        fn fread(buffer: *mut c_void, size: usize, count: usize, stream: *mut c_void) -> usize;
        fn fclose(stream: *mut c_void) -> i32;
    }

    #[link(name = "advapi32")]
    unsafe extern "system" {
        fn GetSecurityInfo(
            handle: Handle,
            object_type: u32,
            security_information: u32,
            owner: *mut Handle,
            group: *mut Handle,
            dacl: *mut Handle,
            sacl: *mut Handle,
            descriptor: *mut Handle,
        ) -> u32;
        fn ConvertSecurityDescriptorToStringSecurityDescriptorW(
            descriptor: Handle,
            revision: u32,
            security_information: u32,
            text: *mut *mut u16,
            length: *mut u32,
        ) -> i32;
    }

    fn dacl_string(descriptor: Handle) -> String {
        let mut text: *mut u16 = ptr::null_mut();
        let mut length = 0u32;
        assert_ne!(
            unsafe {
                ConvertSecurityDescriptorToStringSecurityDescriptorW(
                    descriptor,
                    1,
                    4,
                    &mut text,
                    &mut length,
                )
            },
            0
        );
        let allocation = LocalAllocation(text.cast());
        let characters = unsafe { std::slice::from_raw_parts(text, length as usize) };
        let string =
            String::from_utf16(characters.strip_suffix(&[0]).unwrap_or(characters)).unwrap();
        drop(allocation);
        string
    }

    #[test]
    fn exclusive_snapshot_is_read_only_handle_backed_and_deleted_on_last_close() {
        assert!(matches!(
            require_fixed_drive(Path::new(r"\\server\share\folder")),
            Err(RegistryError::UnsupportedPlatform)
        ));
        let contents = b"synthetic snapshot for native file input";
        let digest = ModelDigest(Sha256::digest(contents).into());
        let budget = Arc::new(Budget {
            limit: 1024,
            used: Mutex::new(0),
        });
        let snapshot = read_snapshot(&contents[..], contents.len(), digest, &budget).unwrap();
        let memory_reservation = *budget.used.lock().unwrap();
        let tight_budget = Arc::new(Budget {
            limit: contents.len() * 2 - 1,
            used: Mutex::new(0),
        });
        let tight = read_snapshot(&contents[..], contents.len(), digest, &tight_budget).unwrap();
        let tight_used = *tight_budget.used.lock().unwrap();
        assert!(matches!(
            tight.windows_for_native(&std::env::temp_dir()),
            Err(RegistryError::BudgetExceeded)
        ));
        assert_eq!(*tight_budget.used.lock().unwrap(), tight_used);
        assert!(matches!(
            snapshot.windows_for_native(&std::env::current_exe().unwrap()),
            Err(RegistryError::InvalidConfiguration)
        ));
        let protected = snapshot.windows_for_native(&std::env::temp_dir()).unwrap();
        assert!(protected.digest() == digest);
        assert_eq!(protected.len(), contents.len());
        let expected = private_descriptor().unwrap();
        let mut actual_descriptor: Handle = ptr::null_mut();
        let mut dacl: Handle = ptr::null_mut();
        assert_eq!(
            unsafe {
                GetSecurityInfo(
                    protected._lease._file.as_raw_handle(),
                    1,
                    4,
                    ptr::null_mut(),
                    ptr::null_mut(),
                    &mut dacl,
                    ptr::null_mut(),
                    &mut actual_descriptor,
                )
            },
            0
        );
        let actual_allocation = LocalAllocation(actual_descriptor);
        let expected_dacl = dacl_string(expected.0);
        let actual_dacl = dacl_string(actual_allocation.0);
        assert!(actual_dacl.starts_with("D:P"));
        assert!(actual_dacl == expected_dacl);
        let path = protected.path.clone();
        assert!(File::open(&path).is_err());
        assert!(std::fs::OpenOptions::new().write(true).open(&path).is_err());
        assert!(std::fs::remove_file(&path).is_err());
        let target = path.with_extension("replacement");
        assert!(!target.exists());
        assert!(std::fs::rename(&path, &target).is_err());

        let mut duplicate = protected._lease._file.try_clone().unwrap();
        assert!(duplicate.write_all(b"changed").is_err());
        assert!(duplicate.set_len(1).is_err());
        let mut data = Vec::new();
        duplicate.seek(SeekFrom::Start(0)).unwrap();
        duplicate.read_to_end(&mut data).unwrap();
        assert_eq!(data, contents);
        duplicate.seek(SeekFrom::Start(0)).unwrap();
        let raw = duplicate.into_raw_handle();
        // The CRT takes ownership of this test-only read handle and FILE*.
        let fd = unsafe { _open_osfhandle(raw as isize, 0x8000) };
        if fd < 0 {
            drop(unsafe { File::from_raw_handle(raw) });
            panic!("CRT handle conversion failed");
        }
        let stream = unsafe { _fdopen(fd, c"rb".as_ptr()) };
        if stream.is_null() {
            unsafe { _close(fd) };
            panic!("CRT stream conversion failed");
        }
        let mut observed = vec![0u8; contents.len()];
        let count = unsafe { fread(observed.as_mut_ptr().cast(), 1, observed.len(), stream) };
        assert_eq!(unsafe { fclose(stream) }, 0);
        assert_eq!(count, contents.len());
        assert_eq!(observed, contents);

        let mut escalated: Handle = ptr::null_mut();
        if unsafe {
            DuplicateHandle(
                GetCurrentProcess(),
                protected._lease._file.as_raw_handle(),
                GetCurrentProcess(),
                &mut escalated,
                GENERIC_READ | GENERIC_WRITE,
                0,
                0,
            )
        } != 0
        {
            let mut attempted = unsafe { File::from_raw_handle(escalated) };
            assert!(attempted.write_all(b"changed").is_err());
        }
        let held = Arc::clone(&protected._lease);
        assert_eq!(
            *budget.used.lock().unwrap(),
            memory_reservation + contents.len()
        );
        drop(protected);
        assert!(File::open(&path).is_err());
        assert_eq!(
            *budget.used.lock().unwrap(),
            memory_reservation + contents.len()
        );
        drop(held);
        assert_eq!(*budget.used.lock().unwrap(), memory_reservation);
        assert!(!path.exists());
        assert!(!target.exists());
    }
}
