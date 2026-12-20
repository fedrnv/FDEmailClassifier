//! Narrow ownership boundary around the pinned C++ adapter.
use super::{
    AdmittedModel, Configuration, Control, Device, FinishReason, Generation, GuardPurpose,
    InferenceError, MAX_INPUT_BYTES, MAX_OUTPUT_BYTES, Model, ModelLease,
};
use std::ffi::{CString, c_char, c_int, c_void};
use std::fs::File;
use std::marker::PhantomData;
use std::path::Path;
use std::ptr::NonNull;
use std::rc::Rc;
use std::sync::Arc;

unsafe extern "C" {
    fn fdec_gpu_available() -> c_int;
    fn fdec_model_open(
        path: *const c_char,
        context: u32,
        threads: u32,
        gpu: c_int,
        out: *mut *mut c_void,
    ) -> c_int;
    fn fdec_model_close(model: *mut c_void);
    #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
    fn fdec_shared_models_open(
        base: *const c_char,
        first_adapter: *const c_char,
        second_adapter: *const c_char,
        security: c_int,
        context: u32,
        threads: u32,
        abort: Option<unsafe extern "C" fn(*mut c_void) -> bool>,
        abort_data: *mut c_void,
        first_out: *mut *mut c_void,
        second_out: *mut *mut c_void,
        security_out: *mut *mut c_void,
    ) -> c_int;
    #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
    fn fdec_shared_model_close(model: *mut c_void);
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_live(which: c_int) -> c_int;
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_decode_calls() -> c_int;
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_cache(model: *mut c_void) -> c_int;
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_mla_dimensions(key: u32, value: u32) -> c_int;
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_ubatch(model: *mut c_void) -> u32;
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    fn fdec_shared_test_no_memory(model: *mut c_void) -> c_int;
    #[cfg(windows)]
    fn fdec_model_open_windows_handle(
        source: *mut c_void,
        context: u32,
        threads: u32,
        gpu: c_int,
        out: *mut *mut c_void,
    ) -> c_int;
    fn fdec_model_tokenize(
        model: *mut c_void,
        input: *const u8,
        input_len: usize,
        tokens: *mut i32,
        capacity: usize,
        written: *mut usize,
    ) -> c_int;
    fn fdec_model_generate(
        model: *mut c_void,
        input: *const u8,
        input_len: usize,
        max_tokens: u32,
        output: *mut u8,
        capacity: usize,
        written: *mut usize,
        ended: *mut u32,
        abort: Option<unsafe extern "C" fn(*mut c_void) -> bool>,
        abort_data: *mut c_void,
    ) -> c_int;
    fn fdec_model_security_features(
        handle: *mut c_void,
        input: *const u8,
        input_len: usize,
        output: *mut f32,
        capacity: usize,
        written: *mut usize,
        abort: Option<unsafe extern "C" fn(*mut c_void) -> bool>,
        abort_data: *mut c_void,
    ) -> c_int;
    fn fdec_model_validate_untrusted_span(
        handle: *mut c_void,
        input: *const u8,
        input_len: usize,
        start: usize,
        end: usize,
        general: c_int,
        abort: Option<unsafe extern "C" fn(*mut c_void) -> bool>,
        abort_data: *mut c_void,
    ) -> c_int;
}

#[cfg(feature = "llama-cpp-avx2")]
fn required_cpu_features(
    sse42: bool,
    avx: bool,
    avx2: bool,
    fma: bool,
    f16c: bool,
    bmi2: bool,
) -> bool {
    sse42 && avx && avx2 && fma && f16c && bmi2
}

fn cpu_backend_supported() -> bool {
    #[cfg(all(feature = "llama-cpp-avx2", target_arch = "x86_64"))]
    {
        required_cpu_features(
            std::is_x86_feature_detected!("sse4.2"),
            std::is_x86_feature_detected!("avx"),
            std::is_x86_feature_detected!("avx2"),
            std::is_x86_feature_detected!("fma"),
            std::is_x86_feature_detected!("f16c"),
            std::is_x86_feature_detected!("bmi2"),
        )
    }
    #[cfg(not(feature = "llama-cpp-avx2"))]
    {
        true
    }
    #[cfg(all(feature = "llama-cpp-avx2", not(target_arch = "x86_64")))]
    {
        false
    }
}

pub(super) fn gpu_available() -> bool {
    if !cpu_backend_supported() {
        return false;
    }
    // The adapter catches exceptions and returns one only for an available backend.
    unsafe { fdec_gpu_available() == 1 }
}

fn status(code: c_int) -> Result<(), InferenceError> {
    match code {
        0 => Ok(()),
        1 => Err(InferenceError::InvalidInput),
        2 => Err(InferenceError::InvalidModel),
        3 => Err(InferenceError::ContextLimit),
        4 => Err(InferenceError::OutputLimit),
        6 => Err(InferenceError::Cancelled),
        _ => Err(InferenceError::InferenceFailed),
    }
}

pub(super) struct NativeModel {
    handle: NonNull<c_void>,
    context_tokens: u32,
    device: Device,
    guard_general: bool,
    guard_security: bool,
    // Drop only after the native context and model (which can mmap the file).
    _lease: Arc<dyn ModelLease>,
    #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
    _shared_leases: Option<Rc<Vec<Arc<dyn ModelLease>>>>,
    #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
    shared_native: bool,
    #[cfg(windows)]
    _windows_use: Option<WindowsUse>,
    // The pinned backend has not been qualified for cross-thread ownership.
    _not_send_or_sync: PhantomData<Rc<()>>,
}

#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
static TEST_SHARED_OUTPUT: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(super) fn test_shared_output(enabled: bool) {
    TEST_SHARED_OUTPUT.store(enabled, std::sync::atomic::Ordering::SeqCst);
}
#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(super) fn test_shared_generation_count() -> usize {
    usize::try_from(unsafe { fdec_shared_test_decode_calls() }).unwrap_or(0)
}

#[cfg(windows)]
struct WindowsUse(Arc<crate::models::WindowsSnapshot>);
#[cfg(windows)]
impl WindowsUse {
    fn acquire(snapshot: &Arc<crate::models::WindowsSnapshot>) -> Result<Self, InferenceError> {
        use std::sync::atomic::Ordering;
        snapshot
            ._lease
            .in_use
            .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
            .map_err(|_| InferenceError::ModelUnavailable)?;
        Ok(Self(Arc::clone(snapshot)))
    }
}
#[cfg(windows)]
impl Drop for WindowsUse {
    fn drop(&mut self) {
        self.0
            ._lease
            .in_use
            .store(false, std::sync::atomic::Ordering::Release);
    }
}

impl NativeModel {
    fn generate_inner(
        &mut self,
        prompt: &str,
        max_tokens: u32,
        control: Option<&Control>,
    ) -> Result<Generation, InferenceError> {
        Self::validate_input(prompt)?;
        if max_tokens == 0 || max_tokens >= self.context_tokens {
            return Err(InferenceError::InvalidInput);
        }
        if control.is_some_and(Control::should_stop) {
            return Err(InferenceError::Cancelled);
        }
        let mut output = vec![0; MAX_OUTPUT_BYTES];
        let mut written = 0;
        let mut ended = 0;
        // The adapter resets its callback before returning; the borrowed control
        // remains alive and Sync throughout the native call and all callbacks.
        let callback =
            control.map(|_| abort_requested as unsafe extern "C" fn(*mut c_void) -> bool);
        let data = control.map_or(std::ptr::null_mut(), |c| {
            (c as *const Control).cast_mut().cast()
        });
        status(unsafe {
            fdec_model_generate(
                self.handle.as_ptr(),
                prompt.as_ptr(),
                prompt.len(),
                max_tokens,
                output.as_mut_ptr(),
                output.len(),
                &mut written,
                &mut ended,
                callback,
                data,
            )
        })?;
        if control.is_some_and(Control::should_stop) {
            return Err(InferenceError::Cancelled);
        }
        if written > output.len() || ended > 1 {
            return Err(InferenceError::InferenceFailed);
        }
        output.truncate(written);
        Ok(Generation {
            bytes: output,
            finish_reason: if ended == 1 {
                FinishReason::EndOfSequence
            } else {
                FinishReason::TokenLimit
            },
        })
    }
    pub(super) fn open(
        admitted: &AdmittedModel,
        config: Configuration,
        device: Device,
    ) -> Result<Self, InferenceError> {
        Self::open_with_guard(admitted, config, device, false)
    }

    #[cfg(any(target_os = "linux", windows))]
    pub(super) fn open_topics(
        admitted: &AdmittedModel,
        config: Configuration,
    ) -> Result<Self, InferenceError> {
        Self::open_with_guard(admitted, config, Device::Cpu, true)
    }

    fn open_with_guard(
        admitted: &AdmittedModel,
        config: Configuration,
        device: Device,
        topics_only: bool,
    ) -> Result<Self, InferenceError> {
        if !cpu_backend_supported() {
            return Err(InferenceError::BackendUnavailable);
        }
        let mut handle = std::ptr::null_mut();
        #[cfg(windows)]
        let windows_use = admitted
            .windows_snapshot
            .as_ref()
            .map(WindowsUse::acquire)
            .transpose()?;
        #[cfg(windows)]
        let identity = windows_use
            .as_ref()
            .map(|snapshot| snapshot.0.digest().to_hex());
        #[cfg(target_os = "linux")]
        let identity = sealed_model_identity(admitted);
        #[cfg(not(any(windows, target_os = "linux")))]
        let identity: Option<String> = None;
        let (guard_general, guard_security) = if topics_only {
            if !qualified_topics_guard(identity.as_deref()) {
                return Err(InferenceError::ModelUnavailable);
            }
            (true, false)
        } else {
            qualified_guard_roles(identity.as_deref())
        };
        #[cfg(windows)]
        if let Some(snapshot) = windows_use.as_ref() {
            use std::os::windows::io::AsRawHandle;
            // The adapter duplicates the exclusive read-only handle and owns
            // its CRT stream. The guard prevents shared-position races and
            // retains the protected lease until after native model destruction.
            status(unsafe {
                fdec_model_open_windows_handle(
                    snapshot.0._lease._file.as_raw_handle(),
                    config.context_tokens,
                    config.threads,
                    i32::from(device == Device::Gpu),
                    &mut handle,
                )
            })?;
        } else {
            open_by_path(admitted, config, device, &mut handle)?;
        }
        #[cfg(not(windows))]
        open_by_path(admitted, config, device, &mut handle)?;
        let handle = NonNull::new(handle).ok_or(InferenceError::InferenceFailed)?;
        Ok(Self {
            handle,
            context_tokens: config.context_tokens,
            device,
            guard_general,
            guard_security,
            _lease: Arc::clone(&admitted.lease),
            #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
            _shared_leases: None,
            #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
            shared_native: false,
            #[cfg(windows)]
            _windows_use: windows_use,
            _not_send_or_sync: PhantomData,
        })
    }

    fn validate_input(input: &str) -> Result<(), InferenceError> {
        if input.is_empty() || input.len() > MAX_INPUT_BYTES || input.as_bytes().contains(&0) {
            Err(InferenceError::InvalidInput)
        } else {
            Ok(())
        }
    }
}

#[cfg(fdec_private_guard)]
include!(concat!(env!("OUT_DIR"), "/private_guard_identities.rs"));
#[cfg(not(fdec_private_guard))]
const PRIVATE_GUARD_IDENTITIES: &[(&str, bool, bool)] = &[];

#[cfg(all(
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    fdec_private_shared_guard
))]
include!(concat!(
    env!("OUT_DIR"),
    "/private_shared_guard_identities.rs"
));
#[cfg(all(
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    not(fdec_private_shared_guard)
))]
const PRIVATE_SHARED_GUARDS: &[(&str, Option<&str>, u8)] = &[];

// Retained provider 833 identity from the authenticated selected-package record.
const RETAINED_TOPIC_MODEL: &str =
    "7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734";

fn qualified_topics_guard(identity: Option<&str>) -> bool {
    match identity {
        Some(RETAINED_TOPIC_MODEL) => true,
        // Exact deterministic GGUFs produced by test_topics_runtime.py. They
        // run the unchanged native vocabulary checks and regular CPU decode.
        #[cfg(feature = "synthetic-fixtures")]
        Some("679461d343590f2c75ef4a41ca5131db248ca62299e7672372932d404855ae58")
        | Some("76701633487dfeed0ab50ffd33e3ea65f6e4e932fae33cddbfe56b31ed2aab53") => true,
        _ => false,
    }
}

fn qualified_guard_roles(identity: Option<&str>) -> (bool, bool) {
    qualified_guard_roles_with_private(identity, PRIVATE_GUARD_IDENTITIES)
}

fn qualified_guard_roles_with_private(
    identity: Option<&str>,
    private: &[(&str, bool, bool)],
) -> (bool, bool) {
    match identity {
        Some(RETAINED_TOPIC_MODEL)
        | Some("af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f") => (true, false),
        Some("6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e") => (false, true),
        #[cfg(test)]
        Some("734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6") => (true, true),
        Some(identity) => private
            .iter()
            .find_map(|&(digest, general, security)| {
                (identity == digest).then_some((general, security))
            })
            .unwrap_or((false, false)),
        None => (false, false),
    }
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
fn shared_security_guard(original: bool, identity: &str, private: &[(&str, bool, bool)]) -> bool {
    original && qualified_guard_roles_with_private(Some(identity), private).1
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
fn shared_tuple_guard(
    base: &str,
    adapter: Option<&str>,
    role: u8,
    private: &[(&str, Option<&str>, u8)],
) -> bool {
    if !matches!((role, adapter), (0 | 1, Some(_)) | (2, None)) {
        return false;
    }
    private
        .iter()
        .any(|&(b, a, r)| b == base && a == adapter && r == role)
}

#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
pub(super) fn test_shared_tuple_guard(base: &str, adapter: Option<&str>, role: u8) -> bool {
    shared_tuple_guard(base, adapter, role, PRIVATE_SHARED_GUARDS)
}

#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
#[test]
fn shared_tuple_guard_never_inherits_a_different_role_or_adapter() {
    let pairs = &[
        ("base", Some("a"), 0),
        ("base", Some("b"), 1),
        ("base", None, 2),
    ];
    assert!(shared_tuple_guard("base", Some("a"), 0, pairs));
    assert!(shared_tuple_guard("base", Some("b"), 1, pairs));
    assert!(shared_tuple_guard("base", None, 2, pairs));
    for (base, adapter, role) in [
        ("other", Some("a"), 0),
        ("base", Some("b"), 0),
        ("base", Some("a"), 1),
        ("base", None, 0),
        ("base", Some("a"), 2),
        ("base", None, 3),
    ] {
        assert!(!shared_tuple_guard(base, adapter, role, pairs));
    }
    assert!(!shared_tuple_guard("base", Some("a"), 0, &[]));
}

#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
#[test]
fn single_model_private_guard_does_not_qualify_shared_derivative() {
    let digest = "1111111111111111111111111111111111111111111111111111111111111111";
    let private = &[(digest, true, true)];
    assert!(shared_security_guard(true, digest, private));
    assert!(!shared_security_guard(false, digest, private));
}

#[cfg(test)]
#[test]
fn selected_guard_roles_are_bound_to_exact_digests() {
    assert_eq!(
        qualified_guard_roles(Some(
            "7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734"
        )),
        (true, false)
    );
    assert_eq!(
        qualified_guard_roles(Some(
            "af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f"
        )),
        (true, false)
    );
    assert_eq!(
        qualified_guard_roles(Some(
            "6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e"
        )),
        (false, true)
    );
    assert_eq!(qualified_guard_roles(Some("incorrect")), (false, false));
    assert_eq!(qualified_guard_roles(None), (false, false));
}

#[cfg(test)]
#[test]
fn private_guard_identity_is_exact_role_bound_and_cannot_override_originals() {
    let general = "1111111111111111111111111111111111111111111111111111111111111111";
    let security = "2222222222222222222222222222222222222222222222222222222222222222";
    let original = "7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734";
    let private = &[
        (general, true, false),
        (security, false, true),
        (original, false, true),
    ];
    assert_eq!(
        qualified_guard_roles_with_private(Some(general), private),
        (true, false)
    );
    assert_eq!(
        qualified_guard_roles_with_private(Some(security), private),
        (false, true)
    );
    assert_eq!(
        qualified_guard_roles_with_private(Some(original), private),
        (true, false)
    );
    assert_eq!(
        qualified_guard_roles_with_private(Some("incorrect"), private),
        (false, false)
    );
    assert_eq!(
        qualified_guard_roles_with_private(None, private),
        (false, false)
    );
}

#[cfg(target_os = "linux")]
fn sealed_model_identity(admitted: &AdmittedModel) -> Option<String> {
    use sha2::{Digest, Sha256};
    use std::os::fd::AsRawFd;
    use std::os::unix::fs::FileExt;
    unsafe extern "C" {
        fn fcntl(fd: c_int, command: c_int, ...) -> c_int;
    }
    let file = admitted.lease.file();
    let fd = file.as_raw_fd();
    let seals = unsafe { fcntl(fd, 1034) };
    if admitted.path != format!("/proc/self/fd/{fd}") || seals < 0 || seals & 0x000f != 0x000f {
        return None;
    }
    let len = file.metadata().ok()?.len();
    if len == 0 || len > 8 * 1024 * 1024 * 1024 {
        return None;
    }
    let mut sha = Sha256::new();
    let mut offset = 0u64;
    let mut buffer = [0u8; 65536];
    while offset < len {
        let wanted = usize::try_from((len - offset).min(buffer.len() as u64)).ok()?;
        let count = file.read_at(&mut buffer[..wanted], offset).ok()?;
        if count == 0 {
            return None;
        }
        sha.update(&buffer[..count]);
        offset += count as u64;
    }
    if file.metadata().ok()?.len() != len {
        return None;
    }
    Some(format!("{:x}", sha.finalize()))
}

// The owner keeps every role handle private. Controlled operations below do
// not establish model admission or authorize input from a real mailbox.
#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
#[allow(dead_code)]
pub(super) struct SharedModels {
    roles: [Option<NativeModel>; 3],
    origin_pid: u32,
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
impl SharedModels {
    fn role(&mut self, role: usize) -> Result<&mut NativeModel, crate::classifier::ClassifyError> {
        if self.origin_pid != std::process::id() {
            return Err(crate::classifier::ClassifyError::BackendUnavailable);
        }
        self.roles
            .get_mut(role)
            .and_then(Option::as_mut)
            .ok_or(crate::classifier::ClassifyError::BackendUnavailable)
    }

    pub(super) fn classify_bound(
        &mut self,
        binding: &crate::models::selected::manifest::shared::quantized::BoundGeneralPrompt,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        control: &Control,
    ) -> Result<crate::classifier::Outcome, crate::classifier::ClassifyError> {
        let role = binding.role();
        let prompt = binding.prompt();
        crate::classifier::classify_evaluated_controlled(
            self.role(role)?,
            email,
            settings,
            prompt,
            control,
        )
    }

    pub(super) fn security_features_bound(
        &mut self,
        email: &crate::email::PreparedEmail,
        control: &Control,
    ) -> Result<Vec<f32>, crate::classifier::ClassifyError> {
        crate::classifier::security::extract_features(self.role(2)?, email, control)
    }

    pub(super) fn classify_bound_strict(
        &mut self,
        binding: &crate::models::selected::manifest::shared::quantized::BoundGeneralPrompt,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        control: &Control,
    ) -> Result<crate::classifier::Outcome, crate::classifier::StrictClassifyError> {
        let role = self.role(binding.role())?;
        crate::classifier::classify_evaluated_controlled_strict(
            role,
            email,
            settings,
            binding.prompt(),
            control,
        )
    }

    pub(super) fn security_features_bound_strict(
        &mut self,
        email: &crate::email::PreparedEmail,
        control: &Control,
    ) -> Result<Vec<f32>, crate::classifier::StrictClassifyError> {
        crate::classifier::security::extract_features_strict(self.role(2)?, email, control)
    }
}

#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
impl SharedModels {
    fn test_origin(&self) -> Result<(), InferenceError> {
        if self.origin_pid != std::process::id() {
            return Err(InferenceError::BackendUnavailable);
        }
        Ok(())
    }
    pub(super) fn test_role_mask(&self) -> Result<[bool; 3], InferenceError> {
        self.test_origin()?;
        Ok(self.roles.each_ref().map(Option::is_some))
    }
    pub(super) fn test_features(
        &mut self,
        role: usize,
        input: &str,
        control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        self.test_origin()?;
        self.roles
            .get_mut(role)
            .and_then(Option::as_mut)
            .ok_or(InferenceError::BackendUnavailable)?
            .security_features(input, control)
    }
    pub(super) fn test_guard(
        &mut self,
        role: usize,
        input: &str,
        purpose: GuardPurpose,
    ) -> Result<(), InferenceError> {
        self.test_origin()?;
        self.roles
            .get_mut(role)
            .and_then(Option::as_mut)
            .ok_or(InferenceError::BackendUnavailable)?
            .validate_untrusted_span(input, 0..input.len(), purpose, None)
    }
}

#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(super) fn test_shared_live_counts() -> [i32; 4] {
    [0, 1, 2, 3].map(|which| unsafe { fdec_shared_test_live(which) })
}

#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
static TEST_CANCEL_AFTER_BASE: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(all(
    test,
    target_os = "linux",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(super) fn test_cancel_after_shared_base() {
    TEST_CANCEL_AFTER_BASE.store(true, std::sync::atomic::Ordering::SeqCst);
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
impl Drop for SharedModels {
    fn drop(&mut self) {
        if self.origin_pid != std::process::id() {
            // A forked child can inherit backend locks held by vanished
            // threads. The child must leave native objects and their leases
            // untouched for the operating system to reclaim on exit.
            for role in &mut self.roles {
                if let Some(model) = role.take() {
                    std::mem::forget(model);
                }
            }
        }
    }
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
struct SharedRawHandles {
    handles: [*mut c_void; 3],
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
impl Drop for SharedRawHandles {
    fn drop(&mut self) {
        for (index, handle) in self.handles.iter().copied().enumerate() {
            if !handle.is_null() && !self.handles[..index].contains(&handle) {
                // Every non-null handle is owned by this guard until taken.
                unsafe { fdec_shared_model_close(handle) }
            }
        }
    }
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
#[allow(dead_code)]
pub(super) fn open_shared_models(
    base: &AdmittedModel,
    first_adapter: Option<&AdmittedModel>,
    second_adapter: Option<&AdmittedModel>,
    security: bool,
    config: Configuration,
    control: &Control,
) -> Result<SharedModels, InferenceError> {
    open_shared_models_with_guard(
        base,
        first_adapter,
        second_adapter,
        security,
        config,
        control,
        true,
    )
}

// Derivative callers cannot select the original model's guard qualification.
#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
pub(super) fn open_quantized_shared_models(
    base: &AdmittedModel,
    first_adapter: Option<&AdmittedModel>,
    second_adapter: Option<&AdmittedModel>,
    security: bool,
    config: Configuration,
    control: &Control,
) -> Result<SharedModels, InferenceError> {
    open_shared_models_with_guard(
        base,
        first_adapter,
        second_adapter,
        security,
        config,
        control,
        false,
    )
}

#[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
fn open_shared_models_with_guard(
    base: &AdmittedModel,
    first_adapter: Option<&AdmittedModel>,
    second_adapter: Option<&AdmittedModel>,
    security: bool,
    config: Configuration,
    control: &Control,
    original_guard: bool,
) -> Result<SharedModels, InferenceError> {
    config.validate()?;
    if config.device != Device::Cpu {
        return Err(InferenceError::UnsupportedDevice);
    }
    if first_adapter.is_none() && second_adapter.is_none() && !security {
        return Err(InferenceError::InvalidConfiguration);
    }
    if !cpu_backend_supported() {
        return Err(InferenceError::BackendUnavailable);
    }
    let mut identities = Vec::new();
    for model in std::iter::once(base)
        .chain(first_adapter)
        .chain(second_adapter)
    {
        if control.should_stop() {
            return Err(InferenceError::Cancelled);
        }
        let identity = sealed_model_identity(model).ok_or(InferenceError::ModelUnavailable)?;
        if control.should_stop() {
            return Err(InferenceError::Cancelled);
        }
        if identities.contains(&identity) {
            return Err(InferenceError::InvalidConfiguration);
        }
        identities.push(identity);
    }
    let base_security =
        shared_security_guard(original_guard, &identities[0], PRIVATE_GUARD_IDENTITIES);
    let mut next = 1;
    let first_identity = if first_adapter.is_some() {
        let v = Some(identities[next].as_str());
        next += 1;
        v
    } else {
        None
    };
    let second_identity = if second_adapter.is_some() {
        Some(identities[next].as_str())
    } else {
        None
    };
    let adapters = [first_identity, second_identity, None];
    let c_path = |model: &AdmittedModel| -> Result<CString, InferenceError> {
        let text = model.path.to_str().ok_or(InferenceError::InvalidPath)?;
        CString::new(text).map_err(|_| InferenceError::InvalidPath)
    };
    let base_path = c_path(base)?;
    let first_path = first_adapter.map(c_path).transpose()?;
    let second_path = second_adapter.map(c_path).transpose()?;
    let leases = Rc::new(
        std::iter::once(base)
            .chain(first_adapter)
            .chain(second_adapter)
            .map(|model| Arc::clone(&model.lease))
            .collect::<Vec<_>>(),
    );
    let mut raw = SharedRawHandles {
        handles: [std::ptr::null_mut(); 3],
    };
    let [first_out, second_out, security_out] = &mut raw.handles;
    // Paths refer to sealed, retained descriptors; the C++ constructor owns
    // partial resources transactionally and returns distinct role contexts.
    let result = unsafe {
        fdec_shared_models_open(
            base_path.as_ptr(),
            first_path.as_ref().map_or(std::ptr::null(), |p| p.as_ptr()),
            second_path
                .as_ref()
                .map_or(std::ptr::null(), |p| p.as_ptr()),
            i32::from(security),
            config.context_tokens,
            config.threads,
            Some(abort_requested),
            (control as *const Control).cast_mut().cast(),
            first_out,
            second_out,
            security_out,
        )
    };
    status(result)?;
    if control.should_stop() {
        return Err(InferenceError::Cancelled);
    }
    let wanted = [first_adapter.is_some(), second_adapter.is_some(), security];
    if raw
        .handles
        .iter()
        .zip(wanted)
        .any(|(handle, required)| handle.is_null() == required)
    {
        return Err(InferenceError::InferenceFailed);
    }
    for index in 0..raw.handles.len() {
        if !raw.handles[index].is_null() && raw.handles[..index].contains(&raw.handles[index]) {
            return Err(InferenceError::InferenceFailed);
        }
    }
    let mut roles: [Option<NativeModel>; 3] = [None, None, None];
    for (index, required) in wanted.into_iter().enumerate() {
        if !required {
            continue;
        }
        let pointer = std::mem::replace(&mut raw.handles[index], std::ptr::null_mut());
        let handle = NonNull::new(pointer).ok_or(InferenceError::InferenceFailed)?;
        roles[index] = Some(NativeModel {
            handle,
            context_tokens: config.context_tokens,
            device: Device::Cpu,
            // A derivative is qualified only by an exact independently
            // provisioned base/adapter/role tuple; original guards stay as-is.
            guard_general: !original_guard
                && index < 2
                && shared_tuple_guard(
                    &identities[0],
                    adapters[index],
                    index as u8,
                    PRIVATE_SHARED_GUARDS,
                ),
            guard_security: index == 2
                && (base_security
                    || (!original_guard
                        && shared_tuple_guard(&identities[0], None, 2, PRIVATE_SHARED_GUARDS))),
            _lease: Arc::clone(&base.lease),
            _shared_leases: Some(Rc::clone(&leases)),
            shared_native: true,
            _not_send_or_sync: PhantomData,
        });
    }
    Ok(SharedModels {
        roles,
        origin_pid: std::process::id(),
    })
}

fn open_by_path(
    admitted: &AdmittedModel,
    config: Configuration,
    device: Device,
    handle: &mut *mut c_void,
) -> Result<(), InferenceError> {
    if !same_file(admitted.lease.file(), &admitted.path) {
        return Err(InferenceError::ModelUnavailable);
    }
    let text = admitted.path.to_str().ok_or(InferenceError::InvalidPath)?;
    let path = CString::new(text).map_err(|_| InferenceError::InvalidPath)?;
    // The adapter returns ownership only on success and never retains path.
    status(unsafe {
        fdec_model_open(
            path.as_ptr(),
            config.context_tokens,
            config.threads,
            i32::from(device == Device::Gpu),
            handle,
        )
    })
}

unsafe extern "C" fn abort_requested(data: *mut c_void) -> bool {
    // The adapter calls only while the borrowed Control remains alive.
    let control = unsafe { data.cast::<Control>().as_ref() };
    #[cfg(all(
        test,
        target_os = "linux",
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    if unsafe { fdec_shared_test_live(1) } > 0
        && TEST_CANCEL_AFTER_BASE.swap(false, std::sync::atomic::Ordering::SeqCst)
    {
        if let Some(control) = control {
            control.cancel();
        }
    }
    control.is_none_or(Control::should_stop)
}

// Compare opened objects rather than path metadata, which may omit file IDs on
// Windows. This detects a mismatched lease; the registry must separately prevent
// changes and path replacement between this check and the native open.
fn same_file(lease: &File, path: &Path) -> bool {
    let Ok(other) = File::open(path) else {
        return false;
    };
    let (Ok(a), Ok(b)) = (lease.metadata(), other.metadata()) else {
        return false;
    };
    if !a.is_file() || !b.is_file() {
        return false;
    }
    #[cfg(windows)]
    {
        matches!((windows_file_id(lease), windows_file_id(&other)),
            (Some(a), Some(b)) if a == b)
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        a.dev() == b.dev() && a.ino() == b.ino()
    }
    #[cfg(not(any(windows, unix)))]
    {
        false
    }
}

#[cfg(windows)]
fn windows_file_id(file: &File) -> Option<(u64, [u8; 16])> {
    use std::os::windows::io::AsRawHandle;
    #[repr(C)]
    struct FileIdInfo {
        volume: u64,
        id: [u8; 16],
    }
    unsafe extern "system" {
        fn GetFileInformationByHandleEx(
            handle: *mut c_void,
            class: i32,
            info: *mut c_void,
            size: u32,
        ) -> i32;
    }
    let mut info = FileIdInfo {
        volume: 0,
        id: [0; 16],
    };
    // FILE_ID_INFO is fully initialized, the handle remains borrowed, and the
    // Win32 call writes at most the exact size provided. Class 18 is FileIdInfo.
    let ok = unsafe {
        GetFileInformationByHandleEx(
            file.as_raw_handle(),
            18,
            (&mut info as *mut FileIdInfo).cast(),
            std::mem::size_of::<FileIdInfo>() as u32,
        )
    };
    (ok != 0).then_some((info.volume, info.id))
}

impl Model for NativeModel {
    fn effective_device(&self) -> Device {
        self.device
    }

    fn validate_untrusted_span(
        &mut self,
        input: &str,
        span: std::ops::Range<usize>,
        purpose: GuardPurpose,
        control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        Self::validate_input(input)?;
        if span.start >= span.end
            || span.end > input.len()
            || !input.is_char_boundary(span.start)
            || !input.is_char_boundary(span.end)
        {
            return Err(InferenceError::InvalidInput);
        }
        if !match purpose {
            GuardPurpose::EvaluatedGeneral => self.guard_general,
            GuardPurpose::SelectedSecurity => self.guard_security,
        } {
            return Err(InferenceError::BackendUnavailable);
        }
        if control.is_some_and(Control::should_stop) {
            return Err(InferenceError::Cancelled);
        }
        let callback =
            control.map(|_| abort_requested as unsafe extern "C" fn(*mut c_void) -> bool);
        let data = control.map_or(std::ptr::null_mut(), |c| {
            (c as *const Control).cast_mut().cast()
        });
        status(unsafe {
            fdec_model_validate_untrusted_span(
                self.handle.as_ptr(),
                input.as_ptr(),
                input.len(),
                span.start,
                span.end,
                i32::from(purpose == GuardPurpose::EvaluatedGeneral),
                callback,
                data,
            )
        })?;
        if control.is_some_and(Control::should_stop) {
            return Err(InferenceError::Cancelled);
        }
        Ok(())
    }

    fn tokenize(&mut self, text: &str) -> Result<Vec<i32>, InferenceError> {
        Self::validate_input(text)?;
        let mut tokens = vec![0; self.context_tokens as usize];
        let mut written = 0;
        // All buffers remain live for the call and the exclusive borrow protects the context.
        status(unsafe {
            fdec_model_tokenize(
                self.handle.as_ptr(),
                text.as_ptr(),
                text.len(),
                tokens.as_mut_ptr(),
                tokens.len(),
                &mut written,
            )
        })?;
        if written > tokens.len() {
            return Err(InferenceError::InferenceFailed);
        }
        tokens.truncate(written);
        Ok(tokens)
    }

    fn generate(&mut self, prompt: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError> {
        self.generate_checked(prompt, max_tokens)
            .map(|result| result.bytes)
    }

    fn generate_checked(
        &mut self,
        prompt: &str,
        max_tokens: u32,
    ) -> Result<Generation, InferenceError> {
        self.generate_inner(prompt, max_tokens, None)
    }

    fn generate_controlled(
        &mut self,
        prompt: &str,
        max_tokens: u32,
        control: &Control,
    ) -> Result<Generation, InferenceError> {
        #[cfg(all(
            test,
            target_os = "linux",
            feature = "llama-cpp-shared-lora",
            feature = "synthetic-fixtures"
        ))]
        if self.shared_native && TEST_SHARED_OUTPUT.load(std::sync::atomic::Ordering::SeqCst) {
            Self::validate_input(prompt)?;
            if max_tokens == 0 || max_tokens >= self.context_tokens {
                return Err(InferenceError::InvalidInput);
            }
            if control.should_stop() {
                return Err(InferenceError::Cancelled);
            }
            return Ok(Generation {
                bytes: include_bytes!("../../../../schemas/examples/classified.json").to_vec(),
                finish_reason: FinishReason::EndOfSequence,
            });
        }
        self.generate_inner(prompt, max_tokens, Some(control))
    }

    fn security_features(
        &mut self,
        input: &str,
        control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        Self::validate_input(input)?;
        if self.device != Device::Cpu {
            return Err(InferenceError::UnsupportedDevice);
        }
        if control.should_stop() {
            return Err(InferenceError::Cancelled);
        }
        let mut output = vec![0.0; 4096];
        let mut written = 0;
        status(unsafe {
            fdec_model_security_features(
                self.handle.as_ptr(),
                input.as_ptr(),
                input.len(),
                output.as_mut_ptr(),
                output.len(),
                &mut written,
                Some(abort_requested),
                (control as *const Control).cast_mut().cast(),
            )
        })?;
        if control.should_stop() {
            return Err(InferenceError::Cancelled);
        }
        if written == 0
            || written > output.len()
            || output[..written].iter().any(|v| !v.is_finite())
        {
            return Err(InferenceError::InferenceFailed);
        }
        output.truncate(written);
        Ok(output)
    }
}

impl Drop for NativeModel {
    fn drop(&mut self) {
        #[cfg(all(target_os = "linux", feature = "llama-cpp-shared-lora"))]
        if self.shared_native {
            // Shared handles synchronize and release their context before the
            // common adapter owner; retained leases are dropped afterwards.
            unsafe { fdec_shared_model_close(self.handle.as_ptr()) }
            return;
        }
        // `handle` is created once by fdec_model_open and freed exactly once here.
        unsafe { fdec_model_close(self.handle.as_ptr()) }
    }
}

#[cfg(all(test, feature = "llama-cpp-avx2"))]
mod acceleration_tests {
    use super::*;

    #[test]
    fn every_required_cpu_feature_is_mandatory() {
        assert!(required_cpu_features(true, true, true, true, true, true));
        for missing in 0..6 {
            let mut features = [true; 6];
            features[missing] = false;
            assert!(!required_cpu_features(
                features[0],
                features[1],
                features[2],
                features[3],
                features[4],
                features[5]
            ));
        }
    }

    #[test]
    #[ignore = "requires a CPU or emulator without the accelerated backend features"]
    fn accelerated_build_rejects_unsupported_host_before_native_calls() {
        assert!(!cpu_backend_supported());
        assert!(!gpu_available());
        let exe = std::env::current_exe().unwrap();
        let admitted = AdmittedModel {
            path: exe.clone(),
            lease: Arc::new(File::open(exe).unwrap()),
            #[cfg(windows)]
            windows_snapshot: None,
            evaluated_prompt: None,
        };
        assert!(matches!(
            NativeModel::open(&admitted, Configuration::default(), Device::Cpu),
            Err(InferenceError::BackendUnavailable)
        ));
        assert!(matches!(
            super::super::load(&admitted, Configuration::default()),
            Err(InferenceError::BackendUnavailable)
        ));
        let gpu = Configuration {
            device: Device::Gpu,
            allow_cpu_fallback: true,
            ..Configuration::default()
        };
        assert!(matches!(
            super::super::load(&admitted, gpu),
            Err(InferenceError::BackendUnavailable)
        ));
    }
}

#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
mod shared_tests;

#[cfg(test)]
pub(super) fn exercise_abort_callback(admitted: &AdmittedModel) {
    use std::sync::atomic::{AtomicUsize, Ordering};
    unsafe extern "C" fn abort_after_entry(data: *mut c_void) -> bool {
        // The atomic stays live until fdec_model_generate returns.
        unsafe { &*data.cast::<AtomicUsize>() }.fetch_add(1, Ordering::SeqCst) >= 1
    }
    let mut model = NativeModel::open(admitted, Configuration::default(), Device::Cpu).unwrap();
    let count = AtomicUsize::new(0);
    let mut output = [0u8; MAX_OUTPUT_BYTES];
    let mut written = 0;
    let mut ended = 0;
    let result = unsafe {
        fdec_model_generate(
            model.handle.as_ptr(),
            b"1".as_ptr(),
            1,
            4,
            output.as_mut_ptr(),
            output.len(),
            &mut written,
            &mut ended,
            Some(abort_after_entry),
            (&count as *const AtomicUsize).cast_mut().cast(),
        )
    };
    assert_eq!(result, 6);
    assert!(count.load(Ordering::SeqCst) >= 2);
    // The adapter must remove the borrowed callback before another generation.
    assert!(model.generate("1", 4).is_ok());
}

#[cfg(test)]
pub(super) fn exercise_security_abort_callback(admitted: &AdmittedModel) {
    use std::sync::atomic::{AtomicUsize, Ordering};
    unsafe extern "C" fn abort_after_entry(data: *mut c_void) -> bool {
        // The atomic remains live through decode, synchronization and reset.
        unsafe { &*data.cast::<AtomicUsize>() }.fetch_add(1, Ordering::SeqCst) >= 1
    }
    let mut model = NativeModel::open(admitted, Configuration::default(), Device::Cpu).unwrap();
    let count = AtomicUsize::new(0);
    let mut output = [0.0f32; 4096];
    let mut written = 0;
    let input = br#"{"body":"example","subject":"synthetic"}"#;
    let result = unsafe {
        fdec_model_security_features(
            model.handle.as_ptr(),
            input.as_ptr(),
            input.len(),
            output.as_mut_ptr(),
            output.len(),
            &mut written,
            Some(abort_after_entry),
            (&count as *const AtomicUsize).cast_mut().cast(),
        )
    };
    assert_eq!(result, 6);
    assert_eq!(written, 0);
    assert!(count.load(Ordering::SeqCst) >= 2);
    let control = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(60));
    assert!(
        !model
            .security_features(std::str::from_utf8(input).unwrap(), &control)
            .unwrap()
            .is_empty()
    );
}
