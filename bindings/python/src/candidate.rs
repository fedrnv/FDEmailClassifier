//! Preliminary candidate observations only; never inference admission.
#[cfg(any(target_os = "linux", windows))]
use super::runtime_error;
use super::{BusyError, InvalidInputError, ModelUnavailableError, NativeClassifier};
#[cfg(any(target_os = "linux", windows))]
use fdemailclassifier_core::models::selected::manifest::PreliminaryNativeBundle;
use fdemailclassifier_core::models::{
    ModelDigest,
    selected::{
        SelectedRegistry,
        manifest::{ManifestSelection, PreliminaryLanguageBoundCandidate, PreliminaryVerifiedUse},
        use_authority::{SignedUseInputs, UseContext},
    },
};
use pyo3::{
    prelude::*,
    types::{PyBool, PyBytes, PyDict, PyInt, PyString},
};
#[cfg(any(target_os = "linux", windows))]
use std::time::Duration;
use std::{
    path::PathBuf,
    sync::{
        Arc, Mutex, OnceLock,
        atomic::{AtomicBool, Ordering},
    },
};

pub(super) const MAX_SNAPSHOT_BYTES: u64 = 8 * 1024 * 1024 * 1024;
pub(super) const MAX_MANIFEST_BYTES: usize = 1024 * 1024;
pub(super) const MAX_DESCRIPTION_BYTES: usize = 64 * 1024;
const MAX_GRANT_BYTES: usize = 4096;
const MAX_STATUS_BYTES: usize = 96 * 1024;
static ORIGIN_PID: OnceLock<u32> = OnceLock::new();
static HELD_REGISTRY: AtomicBool = AtomicBool::new(false);

pub(super) fn initialize_process() {
    ORIGIN_PID.get_or_init(std::process::id);
}
pub(super) fn ensure_process() -> PyResult<()> {
    if !is_original_process() {
        return Err(ModelUnavailableError::new_err(
            "candidate unavailable after fork",
        ));
    }
    Ok(())
}
pub(super) fn is_original_process() -> bool {
    ORIGIN_PID.get().copied() == Some(std::process::id())
}
pub(super) fn invalid() -> PyErr {
    InvalidInputError::new_err("invalid candidate input")
}
pub(super) fn rejected() -> PyErr {
    ModelUnavailableError::new_err("candidate verification unavailable")
}

pub(super) fn text<'a>(value: &'a Bound<'_, PyAny>, max: usize) -> PyResult<&'a str> {
    let value = value.downcast_exact::<PyString>().map_err(|_| invalid())?;
    if value.len().map_err(|_| invalid())? > max {
        return Err(invalid());
    }
    let value = value.to_str().map_err(|_| invalid())?;
    if value.is_empty() || value.len() > max || value.contains('\0') {
        return Err(invalid());
    }
    Ok(value)
}
pub(super) fn bytes<'a>(value: &'a Bound<'_, PyAny>, max: usize) -> PyResult<&'a [u8]> {
    let value = value
        .downcast_exact::<PyBytes>()
        .map_err(|_| invalid())?
        .as_bytes();
    if value.is_empty() || value.len() > max {
        return Err(invalid());
    }
    Ok(value)
}
pub(super) fn number(value: &Bound<'_, PyAny>) -> PyResult<u64> {
    value
        .downcast_exact::<PyInt>()
        .map_err(|_| invalid())?
        .extract::<u64>()
        .map_err(|_| invalid())
}
pub(super) fn digest(value: &Bound<'_, PyAny>) -> PyResult<ModelDigest> {
    ModelDigest::parse(text(value, 64)?).map_err(|_| invalid())
}
fn item<'py>(dictionary: &Bound<'py, PyDict>, key: &str) -> PyResult<Bound<'py, PyAny>> {
    dictionary
        .get_item(key)
        .map_err(|_| invalid())?
        .ok_or_else(invalid)
}

pub(super) struct OwnedUse {
    issuer: [u8; 32],
    grant: Vec<u8>,
    grant_signature: [u8; 64],
    status: Vec<u8>,
    status_signature: [u8; 64],
    context: UseContext,
}
impl OwnedUse {
    pub(super) fn parse(value: &Bound<'_, PyAny>) -> PyResult<Self> {
        let d = value.downcast_exact::<PyDict>().map_err(|_| invalid())?;
        if d.len() != 13 {
            return Err(invalid());
        }
        const KEYS: [&str; 13] = [
            "issuer_public_key",
            "grant",
            "grant_signature",
            "status",
            "status_signature",
            "manifest_sha256",
            "description_sha256",
            "installation_sha256",
            "status_sha256",
            "minimum_status_revision",
            "now_utc_seconds",
            "maximum_status_age_seconds",
            "maximum_grant_lifetime_seconds",
        ];
        for (key, _) in d.iter() {
            if !KEYS.contains(&text(&key, 32)?) {
                return Err(invalid());
            }
        }
        let issuer = bytes(&item(d, "issuer_public_key")?, 32)?
            .try_into()
            .map_err(|_| invalid())?;
        let grant = bytes(&item(d, "grant")?, MAX_GRANT_BYTES)?.to_vec();
        let grant_signature = bytes(&item(d, "grant_signature")?, 64)?
            .try_into()
            .map_err(|_| invalid())?;
        let status = bytes(&item(d, "status")?, MAX_STATUS_BYTES)?.to_vec();
        let status_signature = bytes(&item(d, "status_signature")?, 64)?
            .try_into()
            .map_err(|_| invalid())?;
        let context = UseContext {
            manifest_digest: digest(&item(d, "manifest_sha256")?)?,
            description_digest: digest(&item(d, "description_sha256")?)?,
            installation_digest: digest(&item(d, "installation_sha256")?)?,
            status_digest: digest(&item(d, "status_sha256")?)?,
            minimum_status_revision: number(&item(d, "minimum_status_revision")?)?,
            now_utc_seconds: number(&item(d, "now_utc_seconds")?)?,
            maximum_status_age_seconds: number(&item(d, "maximum_status_age_seconds")?)?,
            maximum_grant_lifetime_seconds: number(&item(d, "maximum_grant_lifetime_seconds")?)?,
        };
        Ok(Self {
            issuer,
            grant,
            grant_signature,
            status,
            status_signature,
            context,
        })
    }
    pub(super) fn borrowed(&self) -> SignedUseInputs<'_> {
        SignedUseInputs {
            issuer_public_key: &self.issuer,
            grant_bytes: &self.grant,
            grant_signature: &self.grant_signature,
            status_bytes: &self.status,
            status_signature: &self.status_signature,
            context: &self.context,
        }
    }

    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "native-cpu-shared-lora"
    ))]
    pub(super) fn checked_at(&self) -> u64 {
        self.context.now_utc_seconds
    }

    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "native-cpu-shared-lora"
    ))]
    pub(super) fn minimum_revision(&self) -> u64 {
        self.context.minimum_status_revision
    }

    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "native-cpu-shared-lora"
    ))]
    pub(super) fn set_checked_at(&mut self, now: u64) {
        self.context.now_utc_seconds = now;
    }

    #[cfg(all(
        test,
        target_os = "linux",
        target_pointer_width = "64",
        feature = "native-cpu-shared-lora"
    ))]
    pub(super) fn synthetic_status(
        issuer: [u8; 32],
        status: Vec<u8>,
        signature: [u8; 64],
        now: u64,
        floor: u64,
    ) -> Self {
        let installation = ModelDigest::parse(&"d".repeat(64)).unwrap();
        let observed =
            fdemailclassifier_core::models::selected::use_authority::authenticate_status(
                &issuer,
                installation,
                &status,
                &signature,
            )
            .unwrap();
        Self {
            issuer,
            grant: vec![1],
            grant_signature: [0; 64],
            status,
            status_signature: signature,
            context: UseContext {
                manifest_digest: ModelDigest::parse(&"a".repeat(64)).unwrap(),
                description_digest: ModelDigest::parse(&"b".repeat(64)).unwrap(),
                installation_digest: installation,
                status_digest: observed.digest(),
                minimum_status_revision: floor,
                now_utc_seconds: now,
                maximum_status_age_seconds: 100,
                maximum_grant_lifetime_seconds: 100,
            },
        }
    }
}

pub(super) struct Permit {
    pid: u32,
}
impl Permit {
    pub(super) fn acquire() -> PyResult<Self> {
        ensure_process()?;
        HELD_REGISTRY
            .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
            .map_err(|_| BusyError::new_err("candidate capacity unavailable"))?;
        Ok(Self {
            pid: std::process::id(),
        })
    }
}
impl Drop for Permit {
    fn drop(&mut self) {
        if self.pid == std::process::id() {
            HELD_REGISTRY.store(false, Ordering::Release);
        }
    }
}

// Fields drop in this order; the permit must outlive the candidate snapshots
// and their registry. A forked child must not drop inherited budget mutexes.
pub(super) struct HeldCandidate {
    candidate: Option<Arc<PreliminaryLanguageBoundCandidate>>,
    registry: Option<SelectedRegistry>,
    permit: Option<Permit>,
    pid: u32,
}
impl Drop for HeldCandidate {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.candidate.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.registry.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.permit.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pyclass(frozen, name = "PreliminaryCandidate")]
pub(super) struct PythonCandidate {
    held: Arc<HeldCandidate>,
}

impl HeldCandidate {
    pub(super) fn with_verified<T>(
        &self,
        signed: &Bound<'_, PyAny>,
        action: impl FnOnce(&PreliminaryVerifiedUse<'_>) -> T,
    ) -> PyResult<T> {
        ensure_process()?;
        let signed = OwnedUse::parse(signed)?;
        let candidate = self.candidate.as_ref().ok_or_else(rejected)?;
        let observation = candidate
            .observe_verified_use(&signed.borrowed())
            .map_err(|_| rejected())?;
        Ok(action(&observation))
    }
}

impl PythonCandidate {
    pub(super) fn held(&self) -> PyResult<Arc<HeldCandidate>> {
        ensure_process()?;
        Ok(Arc::clone(&self.held))
    }
}

struct Fields {
    grant_id: String,
    grant_digest: String,
    evidence_digest: String,
    status_digest: String,
    status_revision: u64,
    grant_window: (u64, u64),
    status_window: (u64, u64),
    checked_at: u64,
    issuer: [u8; 32],
    installation: String,
    manifest: String,
    description: String,
    language: String,
}

// The bundle is dropped before HeldCandidate and its process-wide permit.
struct HeldNative {
    #[cfg(any(target_os = "linux", windows))]
    bundle: Option<PreliminaryNativeBundle>,
    held: Option<Arc<HeldCandidate>>,
    pid: u32,
}
impl Drop for HeldNative {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            #[cfg(any(target_os = "linux", windows))]
            if let Some(value) = self.bundle.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.held.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pyclass(frozen, name = "PreliminaryNativeBundle")]
pub(super) struct PythonNativeBundle {
    held: Option<Mutex<Option<Arc<HeldNative>>>>,
    pid: u32,
}

impl Drop for PythonNativeBundle {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(held) = self.held.take()
        {
            // The mutex may have been held by a vanished thread after fork.
            std::mem::forget(held);
        }
    }
}

// Retaining a native observation also retains its bundle and the candidate's
// quota. This is not a trusted status pointer or an admission token.
#[allow(dead_code)]
enum ObservationOwner {
    Candidate(Arc<HeldCandidate>),
    Native(Arc<HeldNative>),
}

#[pyclass(frozen, name = "PreliminaryUseObservation")]
pub(super) struct PythonObservation {
    _owner: ObservationOwner,
    fields: Fields,
}

impl Fields {
    fn from_observation(observation: &PreliminaryVerifiedUse<'_>) -> Self {
        Self {
            grant_id: observation.grant_id().to_hex(),
            grant_digest: observation.grant_digest().to_hex(),
            evidence_digest: observation.evidence_digest().to_hex(),
            status_digest: observation.status_digest().to_hex(),
            status_revision: observation.status_revision(),
            grant_window: observation.grant_window(),
            status_window: observation.status_window(),
            checked_at: observation.checked_at(),
            issuer: *observation.issuer_public_key(),
            installation: observation.installation_digest().to_hex(),
            manifest: observation.manifest_digest().to_hex(),
            description: observation.description_digest().to_hex(),
            language: observation.language().to_owned(),
        }
    }
}

#[pymethods]
impl PythonCandidate {
    fn observe_use(&self, signed: &Bound<'_, PyAny>) -> PyResult<PythonObservation> {
        ensure_process()?;
        let signed = OwnedUse::parse(signed)?;
        let candidate = self.held.candidate.as_ref().ok_or_else(rejected)?;
        let observation = candidate
            .observe_verified_use(&signed.borrowed())
            .map_err(|_| rejected())?;
        Ok(PythonObservation {
            _owner: ObservationOwner::Candidate(Arc::clone(&self.held)),
            fields: Fields::from_observation(&observation),
        })
    }

    #[pyo3(signature = (signed, *, staging_dir=None, model_roles=None))]
    fn prepare_native(
        &self,
        py: Python<'_>,
        signed: &Bound<'_, PyAny>,
        staging_dir: Option<&Bound<'_, PyAny>>,
        model_roles: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<PythonNativeBundle> {
        ensure_process()?;
        let profile = super::profile::parse(model_roles)?;
        let signed = OwnedUse::parse(signed)?;
        #[cfg(windows)]
        let directory = {
            let raw = text(staging_dir.ok_or_else(invalid)?, 4096)?;
            let path = PathBuf::from(raw);
            if !path.is_absolute() || raw.starts_with("//") || raw.starts_with("\\\\") {
                return Err(invalid());
            }
            path
        };
        #[cfg(not(windows))]
        if staging_dir.is_some() {
            return Err(invalid());
        }
        #[cfg(any(target_os = "linux", windows))]
        {
            let held = Arc::clone(&self.held);
            let pid = std::process::id();
            let native = py
                .allow_threads(move || {
                    let candidate = held
                        .candidate
                        .as_ref()
                        .ok_or(fdemailclassifier_core::models::RegistryError::Unavailable)?;
                    #[cfg(target_os = "linux")]
                    let bundle = PreliminaryNativeBundle::prepare_with_profile(
                        candidate,
                        &signed.borrowed(),
                        profile,
                    )?;
                    #[cfg(windows)]
                    let bundle = PreliminaryNativeBundle::prepare_with_profile(
                        candidate,
                        &signed.borrowed(),
                        &directory,
                        profile,
                    )?;
                    Ok::<_, fdemailclassifier_core::models::RegistryError>(HeldNative {
                        bundle: Some(bundle),
                        held: Some(held),
                        pid,
                    })
                })
                .map_err(|error| match error {
                    fdemailclassifier_core::models::RegistryError::Conflict => {
                        BusyError::new_err("native bundle capacity unavailable")
                    }
                    _ => rejected(),
                })?;
            Ok(PythonNativeBundle {
                held: Some(Mutex::new(Some(Arc::new(native)))),
                pid,
            })
        }
        #[cfg(not(any(target_os = "linux", windows)))]
        {
            let _ = (py, signed, profile);
            Err(rejected())
        }
    }

    fn snapshot_budget(&self) -> PyResult<(usize, usize)> {
        ensure_process()?;
        let status = self
            .held
            .registry
            .as_ref()
            .ok_or_else(rejected)?
            .budget_status()
            .map_err(|_| rejected())?;
        Ok((status.used_bytes, status.limit_bytes))
    }
}

#[cfg(any(target_os = "linux", windows))]
pub(super) fn host_limits(
    context_tokens: Option<&Bound<'_, PyAny>>,
    threads: Option<&Bound<'_, PyAny>>,
    queue_capacity: Option<&Bound<'_, PyAny>>,
    request_timeout_seconds: Option<&Bound<'_, PyAny>>,
    startup_timeout_seconds: Option<&Bound<'_, PyAny>>,
) -> PyResult<(
    fdemailclassifier_core::inference::Configuration,
    fdemailclassifier_core::runtime::Limits,
)> {
    let bounded = |value: Option<&Bound<'_, PyAny>>, default| match value {
        Some(value) => number(value),
        None => Ok(default),
    };
    let context_tokens = u32::try_from(bounded(context_tokens, 2048)?).map_err(|_| invalid())?;
    let threads = u32::try_from(bounded(threads, 2)?).map_err(|_| invalid())?;
    let queue_capacity = usize::try_from(bounded(queue_capacity, 1)?).map_err(|_| invalid())?;
    let request_timeout = Duration::from_secs(bounded(request_timeout_seconds, 30)?);
    let startup_timeout = Duration::from_secs(bounded(startup_timeout_seconds, 60)?);
    if !(8..=8192).contains(&context_tokens) || !(1..=16).contains(&threads) {
        return Err(invalid());
    }
    let limits = fdemailclassifier_core::runtime::Limits::new(
        queue_capacity,
        request_timeout,
        startup_timeout,
    )
    .map_err(|_| invalid())?;
    let config = fdemailclassifier_core::inference::Configuration {
        device: fdemailclassifier_core::inference::Device::Cpu,
        allow_cpu_fallback: false,
        context_tokens,
        threads,
    };
    Ok((config, limits))
}

#[pymethods]
impl PythonNativeBundle {
    /// Recheck supplied signed status; this neither admits a model nor proves freshness.
    fn recheck(&self, signed: &Bound<'_, PyAny>) -> PyResult<PythonObservation> {
        ensure_process()?;
        #[cfg(any(target_os = "linux", windows))]
        {
            let signed = OwnedUse::parse(signed)?;
            let held = {
                let slot = self.held.as_ref().ok_or_else(rejected)?;
                let locked = slot.lock().map_err(|_| rejected())?;
                Arc::clone(locked.as_ref().ok_or_else(rejected)?)
            };
            let observation = held
                .bundle
                .as_ref()
                .ok_or_else(rejected)?
                .recheck(&signed.borrowed())
                .map_err(|_| rejected())?;
            Ok(PythonObservation {
                _owner: ObservationOwner::Native(Arc::clone(&held)),
                fields: Fields::from_observation(&observation),
            })
        }
        #[cfg(not(any(target_os = "linux", windows)))]
        {
            let _ = signed;
            Err(rejected())
        }
    }

    /// Consume this bundle once under the local host's independently managed trust.
    #[allow(clippy::too_many_arguments)] // PyO3 exposes the bounded host settings as keywords.
    #[pyo3(signature = (signed, *, context_tokens=None, threads=None, queue_capacity=None,
        request_timeout_seconds=None, startup_timeout_seconds=None, model_roles=None))]
    fn start_host_controlled(
        &self,
        py: Python<'_>,
        signed: &Bound<'_, PyAny>,
        context_tokens: Option<&Bound<'_, PyAny>>,
        threads: Option<&Bound<'_, PyAny>>,
        queue_capacity: Option<&Bound<'_, PyAny>>,
        request_timeout_seconds: Option<&Bound<'_, PyAny>>,
        startup_timeout_seconds: Option<&Bound<'_, PyAny>>,
        model_roles: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<NativeClassifier> {
        ensure_process()?;
        let profile = super::profile::parse(model_roles)?;
        #[cfg(any(target_os = "linux", windows))]
        {
            let signed = OwnedUse::parse(signed)?;
            let (config, limits) = host_limits(
                context_tokens,
                threads,
                queue_capacity,
                request_timeout_seconds,
                startup_timeout_seconds,
            )?;
            let mut native = {
                let slot = self.held.as_ref().ok_or_else(rejected)?;
                let mut locked = slot.lock().map_err(|_| rejected())?;
                let shared = locked.take().ok_or_else(rejected)?;
                match Arc::try_unwrap(shared) {
                    Ok(native) => native,
                    Err(shared) => {
                        *locked = Some(shared);
                        return Err(BusyError::new_err("native bundle is observed"));
                    }
                }
            };
            // From here onward failure consumes the bundle. Keep the candidate
            // permit with the core worker until the native models are gone.
            let bundle = native.bundle.take().ok_or_else(rejected)?;
            let held = native.held.take().ok_or_else(rejected)?;
            let runtime = py.allow_threads(move || {
                fdemailclassifier_core::runtime::selected::SelectedRuntime::start_host_controlled_with_profile(
                    bundle, &signed.borrowed(), Box::new(held), config, limits, profile,
                )
            }).map_err(runtime_error)?;
            NativeClassifier::from_host_runtime(runtime)
        }
        #[cfg(not(any(target_os = "linux", windows)))]
        {
            let _ = (
                py,
                signed,
                context_tokens,
                threads,
                queue_capacity,
                request_timeout_seconds,
                startup_timeout_seconds,
                profile,
            );
            Err(rejected())
        }
    }
}

#[pymethods]
impl PythonObservation {
    #[getter]
    fn grant_id(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.grant_id.clone())
    }
    #[getter]
    fn grant_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.grant_digest.clone())
    }
    #[getter]
    fn evidence_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.evidence_digest.clone())
    }
    #[getter]
    fn status_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.status_digest.clone())
    }
    #[getter]
    fn status_revision(&self) -> PyResult<u64> {
        ensure_process()?;
        Ok(self.fields.status_revision)
    }
    #[getter]
    fn grant_window(&self) -> PyResult<(u64, u64)> {
        ensure_process()?;
        Ok(self.fields.grant_window)
    }
    #[getter]
    fn status_window(&self) -> PyResult<(u64, u64)> {
        ensure_process()?;
        Ok(self.fields.status_window)
    }
    #[getter]
    fn checked_at(&self) -> PyResult<u64> {
        ensure_process()?;
        Ok(self.fields.checked_at)
    }
    #[getter]
    fn issuer_public_key<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyBytes>> {
        ensure_process()?;
        Ok(PyBytes::new(py, &self.fields.issuer))
    }
    #[getter]
    fn installation_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.installation.clone())
    }
    #[getter]
    fn manifest_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.manifest.clone())
    }
    #[getter]
    fn description_digest(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.description.clone())
    }
    #[getter]
    fn language(&self) -> PyResult<String> {
        ensure_process()?;
        Ok(self.fields.language.clone())
    }
}

/// Prepare immutable snapshots only; this never admits or opens a classifier.
// The explicit, independently supplied inputs are the Python trust boundary.
#[allow(clippy::too_many_arguments)]
#[pyfunction]
#[pyo3(signature = (cache_dir, max_file_bytes, total_bytes, manifest, expected_manifest_sha256, description, language, signed, *, shared_model_snapshots=None, model_roles=None))]
pub(super) fn prepare_candidate(
    py: Python<'_>,
    cache_dir: &Bound<'_, PyAny>,
    max_file_bytes: &Bound<'_, PyAny>,
    total_bytes: &Bound<'_, PyAny>,
    manifest: &Bound<'_, PyAny>,
    expected_manifest_sha256: &Bound<'_, PyAny>,
    description: &Bound<'_, PyAny>,
    language: &Bound<'_, PyAny>,
    signed: &Bound<'_, PyAny>,
    shared_model_snapshots: Option<&Bound<'_, PyAny>>,
    model_roles: Option<&Bound<'_, PyAny>>,
) -> PyResult<PythonCandidate> {
    ensure_process()?;
    let profile = super::profile::parse(model_roles)?;
    let shared = match shared_model_snapshots {
        None => false,
        Some(value) => value
            .downcast_exact::<PyBool>()
            .map_err(|_| invalid())?
            .is_true(),
    };
    let cache = text(cache_dir, 4096)?;
    let path = PathBuf::from(cache);
    if !path.is_absolute() || cache.starts_with("//") || cache.starts_with("\\\\") {
        return Err(invalid());
    }
    let max_file = number(max_file_bytes)?;
    let total = number(total_bytes)?;
    if max_file == 0 || total < max_file || total > MAX_SNAPSHOT_BYTES {
        return Err(invalid());
    }
    let max_file = usize::try_from(max_file).map_err(|_| invalid())?;
    let total = usize::try_from(total).map_err(|_| invalid())?;
    let manifest = bytes(manifest, MAX_MANIFEST_BYTES)?;
    let description = bytes(description, MAX_DESCRIPTION_BYTES)?;
    let language = text(language, 64)?;
    let expected_manifest = digest(expected_manifest_sha256)?;
    let permit = Permit::acquire()?;
    let manifest = manifest.to_vec();
    let description = description.to_vec();
    let language = language.to_owned();
    let signed = OwnedUse::parse(signed)?;
    let pid = std::process::id();
    let held = py
        .allow_threads(move || {
            let selection = ManifestSelection::from_manifest(
                &manifest,
                expected_manifest,
                &description,
                &language,
            )?;
            let registry = if shared {
                SelectedRegistry::with_shared_linux_model_snapshots(&path, max_file, total)?
            } else {
                SelectedRegistry::with_budget(&path, max_file, total)?
            };
            let candidate = selection.prepare_language_bound_preliminary_use_with_profile(
                &registry,
                &description,
                &signed.borrowed(),
                profile,
            )?;
            Ok::<_, fdemailclassifier_core::models::RegistryError>(HeldCandidate {
                candidate: Some(Arc::new(candidate)),
                registry: Some(registry),
                permit: Some(permit),
                pid,
            })
        })
        .map_err(|_| rejected())?;
    Ok(PythonCandidate {
        held: Arc::new(held),
    })
}
