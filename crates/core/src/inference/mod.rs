//! Bounded, local inference. Output is untrusted data and never triggers actions.
//!
//! The optional `llama-cpp` feature builds a pinned CPU backend; `llama-vulkan`
//! adds Linux Vulkan offload. No model is downloaded automatically.

use std::fmt;
use std::fs::File;
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Instant;

#[cfg(test)]
mod private_shared_guard_build;

#[cfg(feature = "llama-cpp")]
const MAX_INPUT_BYTES: usize = 16 * 1024;
#[cfg(feature = "llama-cpp")]
const MAX_OUTPUT_BYTES: usize = 16 * 1024;
const MAX_CONTEXT_TOKENS: u32 = 8192;
const MAX_THREADS: u32 = 16;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Device {
    Cpu,
    Gpu,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Configuration {
    pub device: Device,
    /// Permit an unavailable GPU request to use CPU. The effective device is observable.
    pub allow_cpu_fallback: bool,
    pub context_tokens: u32,
    pub threads: u32,
}

impl Default for Configuration {
    fn default() -> Self {
        Self {
            device: Device::Cpu,
            allow_cpu_fallback: false,
            context_tokens: 512,
            threads: 2,
        }
    }
}

impl Configuration {
    fn validate(self) -> Result<(), InferenceError> {
        if !(8..=MAX_CONTEXT_TOKENS).contains(&self.context_tokens)
            || !(1..=MAX_THREADS).contains(&self.threads)
        {
            return Err(InferenceError::InvalidConfiguration);
        }
        Ok(())
    }

    fn effective_device(self, gpu_available: bool) -> Result<Device, InferenceError> {
        self.validate()?;
        match (self.device, self.allow_cpu_fallback, gpu_available) {
            (Device::Cpu, _, _) | (Device::Gpu, true, false) => Ok(Device::Cpu),
            (Device::Gpu, _, true) => Ok(Device::Gpu),
            (Device::Gpu, false, false) => Err(InferenceError::UnsupportedDevice),
        }
    }
}

/// Errors contain static descriptions and never include a path, prompt or model output.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum InferenceError {
    BackendUnavailable,
    UnsupportedDevice,
    InvalidConfiguration,
    InvalidPath,
    ModelUnavailable,
    InvalidModel,
    InvalidInput,
    ContextLimit,
    OutputLimit,
    InferenceFailed,
    CompletionUnavailable,
    Cancelled,
}

impl fmt::Display for InferenceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::BackendUnavailable => "inference backend unavailable",
            Self::UnsupportedDevice => "inference device unsupported",
            Self::InvalidConfiguration => "invalid inference configuration",
            Self::InvalidPath => "invalid model path",
            Self::ModelUnavailable => "model unavailable",
            Self::InvalidModel => "model could not be loaded",
            Self::InvalidInput => "invalid inference input",
            Self::ContextLimit => "inference context limit exceeded",
            Self::OutputLimit => "inference output limit exceeded",
            Self::InferenceFailed => "inference failed",
            Self::CompletionUnavailable => "generation completion unavailable",
            Self::Cancelled => "inference cancelled",
        })
    }
}

impl std::error::Error for InferenceError {}

/// A loaded model owns its native context and is exclusively borrowed for a call.
/// It is not transferable between threads through this interface.
///
/// ```compile_fail
/// fn require_send<T: Send>() {}
/// require_send::<Box<dyn fdemailclassifier_core::inference::Model>>();
/// ```
pub trait Model {
    fn effective_device(&self) -> Device;
    fn tokenize(&mut self, text: &str) -> Result<Vec<i32>, InferenceError>;
    /// Validate an untrusted byte range in the exact serialized input against
    /// this model's supported tokenizer. Unsupported models fail closed.
    /// This does not establish model admission or prevent semantic injection.
    fn validate_untrusted_span(
        &mut self,
        _input: &str,
        _span: std::ops::Range<usize>,
        _purpose: GuardPurpose,
        _control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        Err(InferenceError::BackendUnavailable)
    }
    /// Greedy deterministic generation. The caller must validate the returned bytes.
    fn generate(&mut self, prompt: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError>;
    /// Return bytes only with a trusted completion indication. Existing model
    /// implementations without that indication fail closed by default.
    fn generate_checked(
        &mut self,
        _prompt: &str,
        _max_tokens: u32,
    ) -> Result<Generation, InferenceError> {
        Err(InferenceError::CompletionUnavailable)
    }
    /// Models must opt in explicitly to cooperative cancellation.
    fn generate_controlled(
        &mut self,
        _prompt: &str,
        _max_tokens: u32,
        _control: &Control,
    ) -> Result<Generation, InferenceError> {
        Err(InferenceError::CompletionUnavailable)
    }
    /// Encode canonical subject/body JSON for the selected security heads.
    /// Implementations without a qualified encoder must fail closed.
    /// The returned features can reveal message content and must not be logged.
    fn security_features(
        &mut self,
        _input: &str,
        _control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        Err(InferenceError::BackendUnavailable)
    }
}

/// Distinguishes the selected general prompt from the security encoder input.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum GuardPurpose {
    EvaluatedGeneral,
    SelectedSecurity,
}

// Test-only models have a fixed artificial vocabulary and cannot admit mail.
#[cfg(any(test, feature = "synthetic-fixtures"))]
pub(crate) fn synthetic_span_guard(
    input: &str,
    span: std::ops::Range<usize>,
    control: Option<&Control>,
) -> Result<(), InferenceError> {
    if control.is_some_and(Control::should_stop) {
        return Err(InferenceError::Cancelled);
    }
    if span.start >= span.end
        || span.end > input.len()
        || !input.is_char_boundary(span.start)
        || !input.is_char_boundary(span.end)
    {
        return Err(InferenceError::InvalidInput);
    }
    for token in [
        "<|im_start|>",
        "<|im_end|>",
        "<think>",
        "</think>",
        "<tool_call>",
        "</tool_call>",
        "<tool_response>",
        "</tool_response>",
        "</s>",
    ] {
        if input
            .match_indices(token)
            .any(|(start, _)| start < span.end && start + token.len() > span.start)
        {
            return Err(InferenceError::InvalidInput);
        }
    }
    Ok(())
}

/// A shared cancellation signal and absolute deadline. Contains no message data.
#[derive(Clone)]
pub struct Control {
    cancelled: Arc<AtomicBool>,
    deadline: Instant,
}
impl Control {
    pub fn new(deadline: Instant) -> Self {
        Self {
            cancelled: Arc::new(AtomicBool::new(false)),
            deadline,
        }
    }
    pub fn cancel(&self) {
        self.cancelled.store(true, Ordering::Release);
    }
    pub fn is_cancelled(&self) -> bool {
        self.cancelled.load(Ordering::Acquire)
    }
    pub fn is_expired(&self) -> bool {
        Instant::now() >= self.deadline
    }
    pub fn should_stop(&self) -> bool {
        self.is_cancelled() || self.is_expired()
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FinishReason {
    EndOfSequence,
    TokenLimit,
}

/// No Debug implementation: generated bytes may contain private content.
pub struct Generation {
    pub bytes: Vec<u8>,
    pub finish_reason: FinishReason,
}

/// Internal owner for an immutable native input and its associated resources.
/// Admission remains a separate decision and is not constructed by this trait.
pub(crate) trait ModelLease: Send + Sync {
    #[cfg(feature = "llama-cpp")]
    fn file(&self) -> &File;
}

impl ModelLease for File {
    #[cfg(feature = "llama-cpp")]
    fn file(&self) -> &File {
        self
    }
}

/// A model package accepted by the model registry after identity, rights and
/// compatibility checks. The registry does not issue admission tokens, so external
/// callers cannot construct this type or activate a model through this API. An
/// admitted file must remain immutable until the native backend stops using it.
/// On Windows the internal adapter can consume an exclusive snapshot handle;
/// merely holding a normal open file does not itself ensure immutability.
///
/// ```compile_fail
/// let _model = fdemailclassifier_core::inference::AdmittedModel {
///     path: "unverified.gguf".into(),
/// };
/// ```
pub struct AdmittedModel {
    pub(crate) path: PathBuf,
    pub(crate) lease: Arc<dyn ModelLease>,
    #[cfg(windows)]
    pub(crate) windows_snapshot: Option<Arc<crate::models::WindowsSnapshot>>,
    // Future admission must authenticate and bind this descriptor to this
    // exact model before constructing the token. No public constructor exists.
    pub(crate) evaluated_prompt: Option<Arc<crate::classifier::EvaluatedPrompt>>,
}

/// Open an already admitted local model; no model is downloaded or approved here.
pub fn load(
    model: &AdmittedModel,
    config: Configuration,
) -> Result<Box<dyn Model>, InferenceError> {
    config.validate()?;
    #[cfg(feature = "llama-cpp")]
    let gpu_available = config.device == Device::Gpu && native::gpu_available();
    #[cfg(not(feature = "llama-cpp"))]
    let gpu_available = false;
    let device = config.effective_device(gpu_available)?;
    #[cfg(feature = "llama-cpp")]
    {
        native::NativeModel::open(model, config, device)
            .map(|model| Box::new(model) as Box<dyn Model>)
    }
    #[cfg(not(feature = "llama-cpp"))]
    {
        let _ = (&model.path, &model.lease, device);
        #[cfg(windows)]
        let _ = &model.windows_snapshot;
        Err(InferenceError::BackendUnavailable)
    }
}

/// Open the exact guard-qualified provider supported by the topic-only runtime.
/// The caller has already checked the separate topic grant and retained the
/// two immutable snapshots through the FDEC-331 candidate.
#[cfg(any(target_os = "linux", windows))]
pub(crate) fn load_topics(
    model: &AdmittedModel,
    config: Configuration,
) -> Result<Box<dyn Model>, InferenceError> {
    config.validate()?;
    if config.device != Device::Cpu {
        return Err(InferenceError::UnsupportedDevice);
    }
    #[cfg(feature = "llama-cpp")]
    {
        native::NativeModel::open_topics(model, config)
            .map(|model| Box::new(model) as Box<dyn Model>)
    }
    #[cfg(not(feature = "llama-cpp"))]
    {
        let _ = model;
        Err(InferenceError::BackendUnavailable)
    }
}

#[cfg(feature = "llama-cpp")]
#[allow(unsafe_code)]
mod native;

/// Internal owner only; it exposes no inference handles or admission API.
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
#[allow(dead_code)] // Holds the native group until its owner is dropped.
pub(crate) struct SharedNativeGroup(native::SharedModels);

/// Only the verified shared-preparation bridge can construct the input token.
/// This function does not establish authority or qualify any general guard.
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub(crate) fn open_shared_native_group(
    inputs: crate::models::selected::manifest::shared::NativeBoundInputs<'_>,
    config: Configuration,
    control: &Control,
) -> Result<SharedNativeGroup, InferenceError> {
    let (base, first, second, security) = inputs.into_models()?;
    native::open_shared_models(
        &base,
        first.as_ref(),
        second.as_ref(),
        security,
        config,
        control,
    )
    .map(SharedNativeGroup)
}

/// A separate derivative-only capability uses only explicitly scoped private guards.
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub(crate) fn open_quantized_shared_native_group(
    inputs: crate::models::selected::manifest::shared::quantized::QuantizedNativeInputs<'_>,
    config: Configuration,
    control: &Control,
) -> Result<SharedNativeGroup, InferenceError> {
    let (base, first, second, security) = inputs.into_models()?;
    native::open_quantized_shared_models(
        &base,
        first.as_ref(),
        second.as_ref(),
        security,
        config,
        control,
    )
    .map(SharedNativeGroup)
}

#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
impl SharedNativeGroup {
    pub(crate) fn classify_bound(
        &mut self,
        binding: &crate::models::selected::manifest::shared::quantized::BoundGeneralPrompt,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        control: &Control,
    ) -> Result<crate::classifier::Outcome, crate::classifier::ClassifyError> {
        self.0.classify_bound(binding, email, settings, control)
    }

    pub(crate) fn security_features_bound(
        &mut self,
        email: &crate::email::PreparedEmail,
        control: &Control,
    ) -> Result<Vec<f32>, crate::classifier::ClassifyError> {
        self.0.security_features_bound(email, control)
    }

    pub(crate) fn classify_bound_strict(
        &mut self,
        binding: &crate::models::selected::manifest::shared::quantized::BoundGeneralPrompt,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        control: &Control,
    ) -> Result<crate::classifier::Outcome, crate::classifier::StrictClassifyError> {
        self.0
            .classify_bound_strict(binding, email, settings, control)
    }

    pub(crate) fn security_features_bound_strict(
        &mut self,
        email: &crate::email::PreparedEmail,
        control: &Control,
    ) -> Result<Vec<f32>, crate::classifier::StrictClassifyError> {
        self.0.security_features_bound_strict(email, control)
    }
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
impl SharedNativeGroup {
    pub(crate) fn test_role_mask(&self) -> Result<[bool; 3], InferenceError> {
        self.0.test_role_mask()
    }
    pub(crate) fn test_features(
        &mut self,
        role: usize,
        input: &str,
        control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        self.0.test_features(role, input, control)
    }
    pub(crate) fn test_guard(
        &mut self,
        role: usize,
        input: &str,
        purpose: GuardPurpose,
    ) -> Result<(), InferenceError> {
        self.0.test_guard(role, input, purpose)
    }
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_shared_live_counts() -> [i32; 4] {
    native::test_shared_live_counts()
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_shared_output(enabled: bool) {
    native::test_shared_output(enabled);
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_shared_generation_count() -> usize {
    native::test_shared_generation_count()
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub(crate) fn test_shared_tuple_guard(base: &str, adapter: Option<&str>, role: u8) -> bool {
    native::test_shared_tuple_guard(base, adapter, role)
}

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_cancel_after_shared_base() {
    native::test_cancel_after_shared_base()
}

#[cfg(test)]
mod tests;

#[cfg(test)]
mod source_integrity;
