//! Bounded, local inference. Output is untrusted data and never triggers actions.
//!
//! The optional `llama-cpp` feature builds a pinned CPU backend. Without it,
//! callers receive `BackendUnavailable`; no model is downloaded automatically.

use std::fmt;
use std::path::Path;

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
    fn effective_device(self) -> Result<Device, InferenceError> {
        if !(8..=MAX_CONTEXT_TOKENS).contains(&self.context_tokens)
            || !(1..=MAX_THREADS).contains(&self.threads)
        {
            return Err(InferenceError::InvalidConfiguration);
        }
        match (self.device, self.allow_cpu_fallback) {
            (Device::Cpu, _) | (Device::Gpu, true) => Ok(Device::Cpu),
            (Device::Gpu, false) => Err(InferenceError::UnsupportedDevice),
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
    /// Greedy deterministic generation. The caller must validate the returned bytes.
    fn generate(&mut self, prompt: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError>;
}

/// Open a local model. Model identity, rights and package admission are caller responsibilities.
pub fn load(path: &Path, config: Configuration) -> Result<Box<dyn Model>, InferenceError> {
    let device = config.effective_device()?;
    #[cfg(feature = "llama-cpp")]
    {
        native::NativeModel::open(path, config, device)
            .map(|model| Box::new(model) as Box<dyn Model>)
    }
    #[cfg(not(feature = "llama-cpp"))]
    {
        let _ = (path, device);
        Err(InferenceError::BackendUnavailable)
    }
}

#[cfg(feature = "llama-cpp")]
#[allow(unsafe_code)]
mod native;

#[cfg(test)]
mod tests;

#[cfg(test)]
mod source_integrity;
