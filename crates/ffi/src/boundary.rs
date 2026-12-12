// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
use fdemailclassifier_core::classifier::Settings;
use fdemailclassifier_core::email::{self, BodyFormat, PreparedEmail};
use fdemailclassifier_core::runtime::RuntimeError;
use fdemailclassifier_core::runtime::selected::{
    SelectedCancellationHandle, SelectedRequest, SelectedRuntime,
};
use std::collections::HashMap;
use std::ffi::c_char;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::{Arc, Mutex, OnceLock};

pub type FdecHandle = u64;
pub type FdecStatus = i32;
pub const FDEC_OK: FdecStatus = 0;
pub const FDEC_INVALID_ARGUMENT: FdecStatus = 1;
pub const FDEC_INVALID_HANDLE: FdecStatus = 2;
pub const FDEC_INVALID_INPUT: FdecStatus = 3;
pub const FDEC_INVALID_LIMITS: FdecStatus = 4;
pub const FDEC_BUSY: FdecStatus = 5;
pub const FDEC_RESOURCE_LIMIT: FdecStatus = 6;
pub const FDEC_UNAVAILABLE: FdecStatus = 7;
pub const FDEC_CANCELLED: FdecStatus = 8;
pub const FDEC_TIMEOUT: FdecStatus = 9;
pub const FDEC_CLASSIFICATION_FAILED: FdecStatus = 10;
pub const FDEC_BUFFER_TOO_SMALL: FdecStatus = 11;
pub const FDEC_PANIC: FdecStatus = 12;
pub const FDEC_CONSUMED: FdecStatus = 13;

const MAX_INPUT: usize = 2_000_000;
const MAX_SESSIONS: usize = 4;
const MAX_REQUESTS: usize = 128;
const MAX_RESULTS: usize = 128;

enum Session {
    Host(SelectedRuntime),
    #[cfg(feature = "synthetic-fixtures")]
    Synthetic(fdemailclassifier_core::runtime::selected::synthetic::SyntheticSelectedSession),
}
impl Session {
    fn submit(
        &self,
        email: PreparedEmail,
        settings: Settings,
    ) -> Result<SelectedRequest, FdecStatus> {
        match self {
            Self::Host(runtime) => runtime.submit(email, settings).map_err(status),
            #[cfg(feature = "synthetic-fixtures")]
            Self::Synthetic(runtime) => {
                if email.subject() != "Synthetic subject"
                    || email.body() != "Synthetic body"
                    || email.subject_truncated()
                    || email.body_truncated()
                {
                    return Err(FDEC_INVALID_INPUT);
                }
                runtime.submit(settings).map_err(status)
            }
        }
    }
}
struct Request {
    pending: Mutex<Option<SelectedRequest>>,
    cancellation: SelectedCancellationHandle,
}
impl Drop for Request {
    fn drop(&mut self) {
        self.cancellation.cancel();
    }
}
#[derive(Clone)]
enum Entry {
    Session(Arc<Session>),
    Request(Arc<Request>),
    Result(Option<Arc<[u8]>>),
}
impl Entry {
    fn kind(&self) -> u8 {
        match self {
            Self::Session(_) => 0,
            Self::Request(_) => 1,
            Self::Result(_) => 2,
        }
    }
}
struct Registry {
    next: u64,
    entries: HashMap<FdecHandle, Entry>,
}
impl Default for Registry {
    fn default() -> Self {
        Self {
            next: 1,
            entries: HashMap::new(),
        }
    }
}
impl Registry {
    fn insert(&mut self, entry: Entry) -> Result<FdecHandle, FdecStatus> {
        let kind = entry.kind();
        let limit = [MAX_SESSIONS, MAX_REQUESTS, MAX_RESULTS][usize::from(kind)];
        if self.entries.values().filter(|e| e.kind() == kind).count() >= limit {
            return Err(FDEC_RESOURCE_LIMIT);
        }
        let handle = self.next;
        self.next = self.next.checked_add(1).ok_or(FDEC_RESOURCE_LIMIT)?;
        self.entries.insert(handle, entry);
        Ok(handle)
    }
}
static REGISTRY: OnceLock<Mutex<Registry>> = OnceLock::new();
static OWNER_PID: AtomicU32 = AtomicU32::new(0);
fn registry() -> Result<&'static Mutex<Registry>, FdecStatus> {
    // Never touch inherited runtime/registry locks in a forked process.
    let current = std::process::id();
    let owner = OWNER_PID
        .compare_exchange(0, current, Ordering::AcqRel, Ordering::Acquire)
        .unwrap_or_else(|owner| owner);
    if owner != 0 && owner != current {
        return Err(FDEC_UNAVAILABLE);
    }
    Ok(REGISTRY.get_or_init(|| Mutex::new(Registry::default())))
}
fn insert(entry: Entry) -> Result<FdecHandle, FdecStatus> {
    registry()?
        .lock()
        .map_err(|_| FDEC_UNAVAILABLE)?
        .insert(entry)
}
fn entry(handle: FdecHandle) -> Result<Entry, FdecStatus> {
    registry()?
        .lock()
        .map_err(|_| FDEC_UNAVAILABLE)?
        .entries
        .get(&handle)
        .cloned()
        .ok_or(FDEC_INVALID_HANDLE)
}
fn session(handle: FdecHandle) -> Result<Arc<Session>, FdecStatus> {
    match entry(handle)? {
        Entry::Session(value) => Ok(value),
        _ => Err(FDEC_INVALID_HANDLE),
    }
}
fn request(handle: FdecHandle) -> Result<Arc<Request>, FdecStatus> {
    match entry(handle)? {
        Entry::Request(value) => Ok(value),
        _ => Err(FDEC_INVALID_HANDLE),
    }
}
fn result(handle: FdecHandle) -> Result<Arc<[u8]>, FdecStatus> {
    match entry(handle)? {
        Entry::Result(Some(value)) => Ok(value),
        _ => Err(FDEC_INVALID_HANDLE),
    }
}
fn status(error: RuntimeError) -> FdecStatus {
    match error {
        RuntimeError::InvalidLimits => FDEC_INVALID_LIMITS,
        RuntimeError::InputRejected => FDEC_INVALID_INPUT,
        RuntimeError::Busy => FDEC_BUSY,
        RuntimeError::ResourceLimit => FDEC_RESOURCE_LIMIT,
        RuntimeError::Unavailable => FDEC_UNAVAILABLE,
        RuntimeError::Cancelled => FDEC_CANCELLED,
        RuntimeError::Timeout => FDEC_TIMEOUT,
        RuntimeError::ClassificationFailed => FDEC_CLASSIFICATION_FAILED,
    }
}
fn boundary(operation: impl FnOnce() -> Result<(), FdecStatus>) -> FdecStatus {
    match catch_unwind(AssertUnwindSafe(operation)) {
        Ok(Ok(())) => FDEC_OK,
        Ok(Err(code)) => code,
        Err(_) => FDEC_PANIC,
    }
}

/// Transfer an existing host-controlled worker into a C-owned session handle.
/// Preserves its admission/status guards and retained-resource ownership. This
/// does not create admission from a path, caller-supplied key or metadata.
pub fn register_runtime(runtime: SelectedRuntime) -> Result<FdecHandle, FdecStatus> {
    insert(Entry::Session(Arc::new(Session::Host(runtime))))
}
unsafe fn output<T: Default>(pointer: *mut T) -> Result<(), FdecStatus> {
    if pointer.is_null() {
        return Err(FDEC_INVALID_ARGUMENT);
    }
    unsafe {
        pointer.write(T::default());
    }
    Ok(())
}
unsafe fn bytes<'a>(pointer: *const u8, len: usize) -> Result<&'a [u8], FdecStatus> {
    if len > MAX_INPUT {
        return Err(FDEC_INVALID_INPUT);
    }
    if len == 0 {
        return Ok(&[]);
    }
    if pointer.is_null() {
        return Err(FDEC_INVALID_ARGUMENT);
    }
    Ok(unsafe { std::slice::from_raw_parts(pointer, len) })
}
fn submit(
    session: Arc<Session>,
    email: PreparedEmail,
    attempts: u32,
) -> Result<FdecHandle, FdecStatus> {
    let settings = Settings::new(u8::try_from(attempts).map_err(|_| FDEC_INVALID_LIMITS)?)
        .map_err(|_| FDEC_INVALID_LIMITS)?;
    let pending = session.submit(email, settings)?;
    let cancellation = pending.cancellation_handle();
    insert(Entry::Request(Arc::new(Request {
        pending: Mutex::new(Some(pending)),
        cancellation,
    })))
}

/// ABI revision, independent of the product release version tuple.
#[unsafe(no_mangle)]
pub extern "C" fn fdec_v1_abi_version() -> u32 {
    1
}

/// Borrow a static UTF-8/NUL-terminated description. Never free it.
#[unsafe(no_mangle)]
pub extern "C" fn fdec_v1_status_message(code: FdecStatus) -> *const c_char {
    let text: &'static [u8] = match code {
        FDEC_OK => b"success\0",
        FDEC_INVALID_ARGUMENT => b"invalid argument\0",
        FDEC_INVALID_HANDLE => b"invalid handle\0",
        FDEC_INVALID_INPUT => b"invalid input\0",
        FDEC_INVALID_LIMITS => b"invalid limits\0",
        FDEC_BUSY => b"inference queue full\0",
        FDEC_RESOURCE_LIMIT => b"resource limit reached\0",
        FDEC_UNAVAILABLE => b"session unavailable\0",
        FDEC_CANCELLED => b"request cancelled\0",
        FDEC_TIMEOUT => b"request deadline exceeded\0",
        FDEC_CLASSIFICATION_FAILED => b"classification failed\0",
        FDEC_BUFFER_TOO_SMALL => b"output buffer too small\0",
        FDEC_PANIC => b"internal panic\0",
        FDEC_CONSUMED => b"request already consumed\0",
        _ => b"unknown status\0",
    };
    text.as_ptr().cast()
}

/// Submit UTF-8 fields. Format 0 is plain text; 1 is HTML. Attempts: 1–3.
/// # Safety
/// Nonempty input ranges must be readable for their lengths. `out_request` must
/// be aligned, writable, and disjoint from inputs throughout the call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_v1_submit_fields(
    session_handle: FdecHandle,
    subject: *const u8,
    subject_len: usize,
    body: *const u8,
    body_len: usize,
    format: u32,
    attempts: u32,
    out_request: *mut FdecHandle,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_request)?;
        }
        let owner = session(session_handle)?;
        if subject_len
            .checked_add(body_len)
            .is_none_or(|len| len > MAX_INPUT)
        {
            return Err(FDEC_INVALID_INPUT);
        }
        let subject = std::str::from_utf8(unsafe { bytes(subject, subject_len)? })
            .map_err(|_| FDEC_INVALID_INPUT)?;
        let body = std::str::from_utf8(unsafe { bytes(body, body_len)? })
            .map_err(|_| FDEC_INVALID_INPUT)?;
        let format = match format {
            0 => BodyFormat::Plain,
            1 => BodyFormat::Html,
            _ => return Err(FDEC_INVALID_ARGUMENT),
        };
        let email = email::from_fields(subject, body, format, email::Limits::default())
            .map_err(|_| FDEC_INVALID_INPUT)?;
        let handle = submit(owner, email, attempts)?;
        unsafe {
            out_request.write(handle);
        }
        Ok(())
    })
}

/// Submit bounded RFC 5322/MIME. Preprocessing excludes attachment contents.
/// # Safety
/// Nonempty input must be readable; `out_request` must be aligned, writable,
/// and disjoint from input for the duration of this call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_v1_submit_mime(
    session_handle: FdecHandle,
    data: *const u8,
    len: usize,
    attempts: u32,
    out_request: *mut FdecHandle,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_request)?;
        }
        let owner = session(session_handle)?;
        let email = email::from_mime(unsafe { bytes(data, len)? }, email::Limits::default())
            .map_err(|_| FDEC_INVALID_INPUT)?;
        let handle = submit(owner, email, attempts)?;
        unsafe {
            out_request.write(handle);
        }
        Ok(())
    })
}

/// Cooperative cancellation, including while another thread waits.
#[unsafe(no_mangle)]
pub extern "C" fn fdec_v1_request_cancel(handle: FdecHandle) -> FdecStatus {
    boundary(|| {
        request(handle)?.cancellation.cancel();
        Ok(())
    })
}

struct ResultReservation {
    handle: FdecHandle,
    keep: bool,
}
impl ResultReservation {
    fn new() -> Result<Self, FdecStatus> {
        Ok(Self {
            handle: insert(Entry::Result(None))?,
            keep: false,
        })
    }
    fn finish(mut self, bytes: Vec<u8>) -> Result<FdecHandle, FdecStatus> {
        let mut registry = registry()?.lock().map_err(|_| FDEC_UNAVAILABLE)?;
        let slot = registry
            .entries
            .get_mut(&self.handle)
            .ok_or(FDEC_INVALID_HANDLE)?;
        if !matches!(slot, Entry::Result(None)) {
            return Err(FDEC_INVALID_HANDLE);
        }
        *slot = Entry::Result(Some(bytes.into()));
        self.keep = true;
        Ok(self.handle)
    }
}
impl Drop for ResultReservation {
    fn drop(&mut self) {
        if !self.keep
            && let Ok(registry) = registry()
            && let Ok(mut registry) = registry.lock()
        {
            registry.entries.remove(&self.handle);
        }
    }
}

/// Consume the response once, waiting only up to the worker deadline. The caller
/// still owns the request handle and must free it after waiting.
/// # Safety
/// `out_result` must be aligned/writable for one handle throughout this call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_v1_request_wait(
    handle: FdecHandle,
    out_result: *mut FdecHandle,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_result)?;
        }
        let request = request(handle)?;
        // Quota failure must not consume the request's response.
        let reservation = ResultReservation::new()?;
        let pending = request
            .pending
            .lock()
            .map_err(|_| FDEC_UNAVAILABLE)?
            .take()
            .ok_or(FDEC_CONSUMED)?;
        let classification = pending.wait_classification().map_err(status)?;
        let bytes = serde_json::to_vec(&classification).map_err(|_| FDEC_CLASSIFICATION_FAILED)?;
        let result = reservation.finish(bytes)?;
        unsafe {
            out_result.write(result);
        }
        Ok(())
    })
}

/// Exact UTF-8 JSON length, excluding any NUL terminator.
/// # Safety
/// `out_size` must be aligned/writable for one `size_t` throughout this call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_v1_result_size(
    handle: FdecHandle,
    out_size: *mut usize,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_size)?;
        }
        let bytes = result(handle)?;
        unsafe {
            out_size.write(bytes.len());
        }
        Ok(())
    })
}

/// Copy exact JSON bytes without a terminator. A short buffer is unchanged and
/// receives BUFFER_TOO_SMALL plus the required length in `out_written`.
/// # Safety
/// `out_written` must be aligned/writable and disjoint from `buffer`. A nonnull
/// buffer must be writable for `capacity` bytes and must not alias library storage.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_v1_result_copy_json(
    handle: FdecHandle,
    buffer: *mut u8,
    capacity: usize,
    out_written: *mut usize,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_written)?;
        }
        let bytes = result(handle)?;
        if capacity < bytes.len() {
            unsafe {
                out_written.write(bytes.len());
            }
            return Err(FDEC_BUFFER_TOO_SMALL);
        }
        if buffer.is_null() {
            return Err(FDEC_INVALID_ARGUMENT);
        }
        unsafe {
            std::ptr::copy_nonoverlapping(bytes.as_ptr(), buffer, bytes.len());
            out_written.write(bytes.len());
        }
        Ok(())
    })
}

/// Release a session, request or result. Zero is a no-op; stale handles are errors.
/// Freeing a request cancels it, including while another thread waits.
#[unsafe(no_mangle)]
pub extern "C" fn fdec_v1_handle_free(handle: FdecHandle) -> FdecStatus {
    boundary(|| {
        let removed = {
            let mut registry = registry()?.lock().map_err(|_| FDEC_UNAVAILABLE)?;
            if handle == 0 {
                return Ok(());
            }
            registry
                .entries
                .remove(&handle)
                .ok_or(FDEC_INVALID_HANDLE)?
        };
        if let Entry::Request(request) = &removed {
            request.cancellation.cancel();
        }
        drop(removed); // No resource destructor runs under the global lock.
        Ok(())
    })
}

/// Fixed-input test session, absent from normal builds. Never model admission.
/// # Safety
/// `out_session` must be aligned/writable for one handle throughout this call.
#[cfg(feature = "synthetic-fixtures")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn fdec_test_v1_session_create(
    blocked: u32,
    out_session: *mut FdecHandle,
) -> FdecStatus {
    boundary(|| {
        unsafe {
            output(out_session)?;
        }
        if blocked > 1 {
            return Err(FDEC_INVALID_ARGUMENT);
        }
        registry()?;
        let runtime = fdemailclassifier_core::runtime::selected::synthetic::session(blocked == 1)
            .map_err(status)?;
        let handle = insert(Entry::Session(Arc::new(Session::Synthetic(runtime))))?;
        unsafe {
            out_session.write(handle);
        }
        Ok(())
    })
}

#[cfg(test)]
mod tests;
