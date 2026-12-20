// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Bounded request-scoped execution of the selected multi-model route.
//!
//! The bundle has no public constructor. Its future admission process must
//! authenticate all identities, licensing, current authority and tolerances.

use super::*;
use crate::classifier::security::{self, SecurityCalibration, SecurityHead};
use crate::models::ModelDigest;
use crate::models::selected::{Component, manifest::PreliminaryVerifiedUse};
use crate::schema::{Classification, calibration::Decision};
use sha2::{Digest, Sha256};

/// A host-selected, nonempty subset of the three exact selected-model roles.
/// This is a resource and routing choice, not model admission or a use grant.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SelectedModelProfile {
    provider_833: bool,
    provider_1234: bool,
    base_encoder: bool,
}

impl SelectedModelProfile {
    /// The original three-component route.
    pub const FULL: Self = Self {
        provider_833: true,
        provider_1234: true,
        base_encoder: true,
    };

    /// Select at least one role; an empty classifier cannot be started.
    pub fn new(
        provider_833: bool,
        provider_1234: bool,
        base_encoder: bool,
    ) -> Result<Self, RuntimeError> {
        if !provider_833 && !provider_1234 && !base_encoder {
            return Err(RuntimeError::InvalidLimits);
        }
        Ok(Self {
            provider_833,
            provider_1234,
            base_encoder,
        })
    }

    pub fn provider_833(self) -> bool {
        self.provider_833
    }
    pub fn provider_1234(self) -> bool {
        self.provider_1234
    }
    pub fn base_encoder(self) -> bool {
        self.base_encoder
    }
    fn count(self) -> usize {
        usize::from(self.provider_833)
            + usize::from(self.provider_1234)
            + usize::from(self.base_encoder)
    }
}

impl Default for SelectedModelProfile {
    fn default() -> Self {
        Self::FULL
    }
}

/// Fixed-input test fixture; absent from normal builds and not model admission.
#[cfg(feature = "synthetic-fixtures")]
#[doc(hidden)]
pub mod synthetic;

#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
mod shared;

#[cfg(any(target_os = "linux", windows))]
pub mod topics;

// The Linux host interface must reject a forked process before touching any
// inherited global runtime lock. Keep the platform-specific initializer small.
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
#[allow(unsafe_code)]
mod host_process;

/// Versioned, host-controlled access to the shared quantized CPU worker.
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub mod quantized_host_v1;

#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
#[allow(unused_imports)]
pub(crate) use shared::{
    QuantizedBoundClassification, QuantizedReceiptBoundClassification, QuantizedRecheckRequest,
    QuantizedRequest, QuantizedRequestReceipt,
};

/// No public constructor: individual model digests are not bundle admission.
///
/// ```compile_fail
/// fn replace(bundle: &mut fdemailclassifier_core::runtime::selected::AdmittedSelectedBundle,
///            model: fdemailclassifier_core::inference::AdmittedModel) {
///     bundle.base_encoder = model;
/// }
/// ```
pub struct AdmittedSelectedBundle {
    pub(crate) provider_833: AdmittedModel,
    pub(crate) provider_1234: AdmittedModel,
    pub(crate) base_encoder: AdmittedModel,
    pub(crate) spam_head: SecurityHead,
    pub(crate) phishing_head: SecurityHead,
    pub(crate) spam_calibration: SecurityCalibration,
    pub(crate) phishing_calibration: SecurityCalibration,
    pub(crate) language: String,
    // Future admission must derive this from the same immutable snapshots
    // used for all three models, prompts, heads and calibrations.
    pub(crate) execution_binding: SelectedExecutionBinding,
    // Must outlive every model, parsed component and protected snapshot.
    #[cfg(any(target_os = "linux", windows))]
    pub(crate) preparation_slot:
        Option<Arc<crate::models::selected::manifest::native_preparation::PreparationSlot>>,
}

/// Identities observed on a retained candidate, not an admission or trust anchor.
///
/// This value is not a constructor for an admitted bundle. A future admission
/// implementation must independently establish authority and bind these exact
/// identities to the native leases and classifier components it constructs.
#[derive(Clone)]
pub struct SelectedExecutionBinding {
    manifest: ModelDigest,
    description: ModelDigest,
    installation: ModelDigest,
    issuer: [u8; 32],
    grant: ModelDigest,
    grant_id: ModelDigest,
    evidence: ModelDigest,
    language: String,
    components: [ModelDigest; 9],
    profile: SelectedModelProfile,
}

impl SelectedExecutionBinding {
    /// Copy identities from a retained, preliminary signed-use observation.
    /// The observation may immediately become stale and does not prove rights.
    pub fn from_observation(observation: &PreliminaryVerifiedUse<'_>) -> Self {
        let roles = [
            Component::Provider833,
            Component::Provider1234,
            Component::BaseEncoder,
            Component::Prompt833,
            Component::Prompt1234,
            Component::SpamHead,
            Component::PhishingHead,
            Component::SpamCalibration,
            Component::PhishingCalibration,
        ];
        Self {
            manifest: observation.manifest_digest(),
            description: observation.description_digest(),
            installation: observation.installation_digest(),
            issuer: *observation.issuer_public_key(),
            grant: observation.grant_digest(),
            grant_id: observation.grant_id(),
            evidence: observation.evidence_digest(),
            language: observation.language().to_owned(),
            components: roles.map(|role| observation.candidate().component_digest(role)),
            profile: SelectedModelProfile::FULL,
        }
    }

    pub(crate) fn matches(&self, other: &Self) -> bool {
        self.manifest == other.manifest
            && self.description == other.description
            && self.installation == other.installation
            && self.issuer == other.issuer
            && self.grant == other.grant
            && self.grant_id == other.grant_id
            && self.evidence == other.evidence
            && self.language == other.language
            && self.components == other.components
            && self.profile == other.profile
    }
}

fn input_digest(email: &PreparedEmail) -> Option<[u8; 32]> {
    if email.subject_truncated()
        || email.body_truncated()
        || email.subject().len().saturating_add(email.body().len()) > MAX_MESSAGE_BYTES
    {
        return None;
    }
    let mut hash = Sha256::new();
    hash.update(b"fdec-selected-request-input/v1\0");
    for text in [email.subject(), email.body()] {
        hash.update((text.len() as u64).to_be_bytes());
        hash.update(text.as_bytes());
    }
    Some(hash.finalize().into())
}

/// Intermediate selected-route result, not a complete classification or action.
pub struct SelectedOutcome {
    /// Empty topics, unknown priority and review when no general model ran.
    pub general: classifier::SelectedGeneralFields,
    pub spam: Decision,
    pub phishing: Decision,
}

impl SelectedOutcome {
    /// Whether a general provider produced the selected general fields.
    pub fn general_available(&self) -> bool {
        !self.general.topics().is_empty()
    }
}

struct Components {
    provider_833: Option<Box<dyn Model>>,
    provider_1234: Option<Box<dyn Model>>,
    base_encoder: Option<Box<dyn Model>>,
    prompt_833: Arc<classifier::EvaluatedPrompt>,
    prompt_1234: Arc<classifier::EvaluatedPrompt>,
    // Models and snapshot handles are dropped before the retained transfer.
    security: SecuritySource,
    // The legacy slot also outlives all owned classifier components.
    #[cfg(any(target_os = "linux", windows))]
    _preparation_slot:
        Option<Arc<crate::models::selected::manifest::native_preparation::PreparationSlot>>,
}

// Keep the pre-existing owned components inline; only the larger retained
// transfer needs an additional allocation.
#[allow(clippy::large_enum_variant)]
enum SecuritySource {
    Owned {
        spam_head: SecurityHead,
        phishing_head: SecurityHead,
        spam_calibration: SecurityCalibration,
        phishing_calibration: SecurityCalibration,
        language: String,
    },
    #[cfg(any(target_os = "linux", windows))]
    Retained(Box<RetainedWorkerOwner>),
    #[cfg(any(target_os = "linux", windows))]
    Topics { _guard: Box<dyn Send> },
}

/// Keeps the host's candidate quota until the exact transfer is destroyed.
/// The trusted binding must supply the permit for this candidate; a generic
/// guard is only a lifetime mechanism, not a model-use authorization. Its Drop
/// must not require Python's GIL, block indefinitely or execute user code.
/// It must itself be safe to drop in its origin process and, if inherited, must
/// not be paired with a transfer created by a different process after fork.
#[cfg(any(target_os = "linux", windows))]
struct RetainedWorkerOwner {
    transfer: crate::models::selected::manifest::native_preparation::RecheckedNativeTransfer,
    guard: Option<Box<dyn Send>>,
    pid: u32,
}

// Ensure failed conversion drops the protected bundle before the host guard.
// In a foreign process the bundle has its own PID-aware drop, and the guard
// must be forgotten without touching potentially inherited synchronization.
#[cfg(any(target_os = "linux", windows))]
struct HostBundleOwner {
    bundle: Option<crate::models::selected::manifest::PreliminaryNativeBundle>,
    guard: Option<Box<dyn Send>>,
    pid: u32,
}

#[cfg(any(target_os = "linux", windows))]
impl Drop for HostBundleOwner {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(guard) = self.guard.take()
        {
            std::mem::forget(guard);
        }
    }
}

#[cfg(any(target_os = "linux", windows))]
#[allow(dead_code)] // called by the future trusted binding
impl RetainedWorkerOwner {
    fn new(
        transfer: crate::models::selected::manifest::native_preparation::RecheckedNativeTransfer,
        guard: Box<dyn Send>,
    ) -> Self {
        let pid = transfer.origin_pid();
        Self {
            transfer,
            guard: Some(guard),
            pid,
        }
    }
}

#[cfg(any(target_os = "linux", windows))]
impl Drop for RetainedWorkerOwner {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(guard) = self.guard.take()
        {
            std::mem::forget(guard);
        }
    }
}

struct SecurityRefs<'a> {
    spam_head: &'a SecurityHead,
    phishing_head: &'a SecurityHead,
    spam_calibration: &'a SecurityCalibration,
    phishing_calibration: &'a SecurityCalibration,
    language: &'a str,
}

impl SecuritySource {
    fn refs(&self) -> Result<SecurityRefs<'_>, RuntimeError> {
        match self {
            #[cfg(any(target_os = "linux", windows))]
            Self::Topics { .. } => Err(RuntimeError::Unavailable),
            Self::Owned {
                spam_head,
                phishing_head,
                spam_calibration,
                phishing_calibration,
                language,
            } => Ok(SecurityRefs {
                spam_head,
                phishing_head,
                spam_calibration,
                phishing_calibration,
                language,
            }),
            #[cfg(any(target_os = "linux", windows))]
            Self::Retained(owner) => {
                let inner = owner
                    .transfer
                    .checked_inner()
                    .map_err(|_| RuntimeError::Unavailable)?;
                let observation = owner
                    .transfer
                    .observation()
                    .map_err(|_| RuntimeError::Unavailable)?;
                Ok(SecurityRefs {
                    spam_head: &inner.spam_head,
                    phishing_head: &inner.phishing_head,
                    spam_calibration: &inner.spam_calibration,
                    phishing_calibration: &inner.phishing_calibration,
                    language: &observation.binding.language,
                })
            }
        }
    }
}

// Internal conversion of retained snapshots; not an authority decision.
#[cfg(target_os = "linux")]
fn retained_model(
    snapshot: &Arc<crate::models::SealedSnapshot>,
    prompt: Option<Arc<classifier::EvaluatedPrompt>>,
) -> Result<AdmittedModel, InferenceError> {
    Ok(AdmittedModel {
        path: snapshot.path().to_owned(),
        lease: snapshot._lease.clone(),
        evaluated_prompt: prompt,
    })
}

#[cfg(windows)]
fn retained_model(
    snapshot: &Arc<crate::models::WindowsSnapshot>,
    prompt: Option<Arc<classifier::EvaluatedPrompt>>,
) -> Result<AdmittedModel, InferenceError> {
    Ok(AdmittedModel {
        path: std::path::PathBuf::new(),
        lease: Arc::new(
            snapshot
                ._lease
                ._file
                .try_clone()
                .map_err(|_| InferenceError::ModelUnavailable)?,
        ),
        windows_snapshot: Some(Arc::clone(snapshot)),
        evaluated_prompt: prompt,
    })
}

impl Components {
    fn profile(&self) -> Result<SelectedModelProfile, RuntimeError> {
        SelectedModelProfile::new(
            self.provider_833.is_some(),
            self.provider_1234.is_some(),
            self.base_encoder.is_some(),
        )
    }

    fn classify(
        &mut self,
        email: &PreparedEmail,
        settings: Settings,
        control: &Control,
    ) -> Result<SelectedOutcome, RuntimeError> {
        let classify = |model: &mut dyn Model, prompt: &classifier::EvaluatedPrompt| {
            classifier::classify_evaluated_controlled(model, email, settings, prompt, control)
                .map_err(|_| {
                    if control.should_stop() {
                        stopped(control)
                    } else {
                        RuntimeError::ClassificationFailed
                    }
                })
        };
        let topics = self
            .provider_833
            .as_mut()
            .map(|model| classify(&mut **model, &self.prompt_833))
            .transpose()?;
        #[cfg(any(target_os = "linux", windows))]
        if matches!(self.security, SecuritySource::Topics { .. }) {
            if control.should_stop() {
                return Err(stopped(control));
            }
            let missing = Decision::Abstained(crate::schema::calibration::Abstention::Unsupported);
            return Ok(SelectedOutcome {
                general: topics.map_or_else(
                    classifier::SelectedGeneralFields::unavailable,
                    classifier::SelectedGeneralFields::topics_only,
                ),
                spam: missing,
                phishing: missing,
            });
        }
        let primary = self
            .provider_1234
            .as_mut()
            .map(|model| classify(&mut **model, &self.prompt_1234))
            .transpose()?;
        // The recovered validation route selects the first classified result
        // for missing fields. Reuse the core's full outcome validation for
        // both candidates; backend errors and interruption already returned.
        let general = if topics.is_none() && primary.is_none() {
            classifier::SelectedGeneralFields::unavailable()
        } else {
            classifier::compose_selected_general(topics.as_ref(), primary.as_ref())
                .or_else(|| classifier::compose_selected_general(topics.as_ref(), topics.as_ref()))
                .or_else(|| {
                    classifier::compose_selected_general(primary.as_ref(), primary.as_ref())
                })
                .ok_or(RuntimeError::ClassificationFailed)?
        };
        let Some(encoder) = self.base_encoder.as_mut() else {
            if control.should_stop() {
                return Err(stopped(control));
            }
            let missing = Decision::Abstained(crate::schema::calibration::Abstention::Unsupported);
            return Ok(SelectedOutcome {
                general,
                spam: missing,
                phishing: missing,
            });
        };
        let features =
            security::extract_features(&mut **encoder, email, control).map_err(|_| {
                if control.should_stop() {
                    stopped(control)
                } else {
                    RuntimeError::ClassificationFailed
                }
            })?;
        let security = self.security.refs()?;
        let spam_score = security
            .spam_head
            .score(&features)
            .map_err(|_| RuntimeError::ClassificationFailed)?;
        let phishing_score = security
            .phishing_head
            .score(&features)
            .map_err(|_| RuntimeError::ClassificationFailed)?;
        if control.should_stop() {
            return Err(stopped(control));
        }
        Ok(SelectedOutcome {
            general,
            spam: security
                .spam_calibration
                .decide(security.language, Some(&spam_score)),
            phishing: security
                .phishing_calibration
                .decide(security.language, Some(&phishing_score)),
        })
    }
}

// Per-request internal diagnostic. It does not imply fresh authority to retry.
#[allow(dead_code)] // Constructed only by the feature-gated Linux shared worker.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum SharedRequestError {
    NativeContextLimit,
    Runtime(RuntimeError),
}

impl From<RuntimeError> for SharedRequestError {
    fn from(error: RuntimeError) -> Self {
        Self::Runtime(error)
    }
}

struct SelectedJob {
    email: PreparedEmail,
    settings: Settings,
    control: Control,
    #[allow(dead_code)] // Read only by the feature-gated Linux shared worker.
    strict_context: bool,
    response: SelectedJobResponse,
}

enum SelectedCommand {
    Classify(SelectedJob),
    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "llama-cpp-shared-lora"
    ))]
    Recheck(shared::QuantizedRecheckJob),
}

enum SelectedJobResponse {
    Ordinary(mpsc::SyncSender<Result<SelectedOutcome, SharedRequestError>>),
    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "llama-cpp-shared-lora"
    ))]
    Quantized(mpsc::SyncSender<Result<shared::QuantizedWorkerOutput, SharedRequestError>>),
}

impl SelectedJobResponse {
    // An ordinary worker cannot turn an ordinary success into a quantized
    // result. Preserve failures, but reject an unexpected success.
    fn send_unbound(self, result: Result<SelectedOutcome, SharedRequestError>) {
        match self {
            Self::Ordinary(sender) => {
                let _ = sender.send(result);
            }
            #[cfg(all(
                target_os = "linux",
                target_pointer_width = "64",
                feature = "llama-cpp-shared-lora"
            ))]
            Self::Quantized(sender) => {
                let error = result.err().unwrap_or(RuntimeError::Unavailable.into());
                let _ = sender.send(Err(error));
            }
        }
    }
}

/// One to three CPU models, one worker and a bounded queue. No mailbox side effects.
pub struct SelectedRuntime {
    sender: Option<mpsc::SyncSender<SelectedCommand>>,
    shutdown: Option<Arc<AtomicBool>>,
    active: Option<Arc<Mutex<Option<Control>>>>,
    request_timeout: Duration,
    execution_binding: Option<Arc<SelectedExecutionBinding>>,
    supports_context_diagnostic: bool,
    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "llama-cpp-shared-lora"
    ))]
    shared_origin_pid: Option<u32>,
}

impl SelectedRuntime {
    /// Consume an exact protected bundle and start a bounded CPU worker under
    /// the calling host's authority. Every outcome consumes the bundle; in its
    /// origin process it is released after any worker using it has exited.
    ///
    /// The caller is the trust boundary. It must independently establish and
    /// protect the issuer, model and installation identities, evidence and
    /// rights, trusted current status and rollback floor, reliable clock, and
    /// authorization for each input. A self-signed grant chosen by this caller
    /// can pass; signature verification does not itself establish these facts.
    /// The supplied time can become stale during startup. The host must recheck
    /// current authority before every request and at result publication. This
    /// method does not authorize or perform mailbox actions.
    ///
    /// `guard` must retain the matching host candidate quota through worker
    /// teardown, originate in the bundle's process, and have a nonblocking
    /// destructor that neither requires the Python GIL nor runs user code.
    /// It is a lifetime mechanism, not proof of authorization or matching quota.
    /// A startup timeout cannot interrupt a native call already in progress;
    /// bundle and guard remain held by the worker until that call returns.
    /// Raw runtime use after fork is not supported.
    #[cfg(any(target_os = "linux", windows))]
    pub fn start_host_controlled(
        bundle: crate::models::selected::manifest::PreliminaryNativeBundle,
        signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
        guard: Box<dyn Send>,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        Self::start_host_controlled_with_profile(
            bundle,
            signed,
            guard,
            config,
            limits,
            SelectedModelProfile::FULL,
        )
    }

    /// Start a selected subset under the same host trust obligations as
    /// `start_host_controlled`. The full candidate remains retained; native
    /// protected copies must include every requested role.
    /// Results from a partial profile require an explicit expected-profile
    /// check at publication. This does not admit quantized models or mail.
    #[cfg(any(target_os = "linux", windows))]
    pub fn start_host_controlled_with_profile(
        bundle: crate::models::selected::manifest::PreliminaryNativeBundle,
        signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
        guard: Box<dyn Send>,
        config: Configuration,
        limits: Limits,
        profile: SelectedModelProfile,
    ) -> Result<Self, RuntimeError> {
        let pid = bundle.origin_pid();
        let mut pending = HostBundleOwner {
            bundle: Some(bundle),
            guard: Some(guard),
            pid,
        };
        if pid != std::process::id() {
            return Err(RuntimeError::Unavailable);
        }
        let transfer = pending
            .bundle
            .take()
            .ok_or(RuntimeError::Unavailable)?
            .into_rechecked_transfer(signed)
            .map_err(|_| RuntimeError::Unavailable)?;
        let guard = pending.guard.take().ok_or(RuntimeError::Unavailable)?;
        let owner = RetainedWorkerOwner::new(transfer, guard);
        let budget = GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone();
        Self::start_rechecked_with_profile(owner, config, limits, budget, profile)
    }

    pub fn start(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        Self::start_with_profile(bundle, config, limits, SelectedModelProfile::FULL)
    }

    /// Start only the selected roles of an independently admitted bundle.
    pub fn start_with_profile(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        limits: Limits,
        profile: SelectedModelProfile,
    ) -> Result<Self, RuntimeError> {
        if bundle.execution_binding.language != bundle.language {
            return Err(RuntimeError::Unavailable);
        }
        if bundle.provider_833.evaluated_prompt.is_none()
            || bundle.provider_1234.evaluated_prompt.is_none()
        {
            return Err(RuntimeError::Unavailable);
        }
        let budget = GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone();
        let mut binding = bundle.execution_binding.clone();
        binding.profile = profile;
        let execution_binding = Arc::new(binding);
        Self::start_inner_bound_controlled_with_profile(
            move |shutdown| Self::load_components_profile(bundle, config, shutdown, profile),
            config,
            limits,
            budget,
            Some(execution_binding),
            profile,
        )
    }

    // Taking the complete bundle keeps its slot alive while partial model
    // loads are unwound. On success the slot becomes the final worker field.
    fn load_components_profile(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        shutdown: &AtomicBool,
        profile: SelectedModelProfile,
    ) -> Result<Components, InferenceError> {
        Self::load_components_with_profile(bundle, config, shutdown, inference::load, profile)
    }

    #[cfg(test)]
    fn load_components_with<F>(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        shutdown: &AtomicBool,
        load: F,
    ) -> Result<Components, InferenceError>
    where
        F: FnMut(&AdmittedModel, Configuration) -> Result<Box<dyn Model>, InferenceError>,
    {
        Self::load_components_with_profile(
            bundle,
            config,
            shutdown,
            load,
            SelectedModelProfile::FULL,
        )
    }

    fn load_components_with_profile<F>(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        shutdown: &AtomicBool,
        mut load: F,
        profile: SelectedModelProfile,
    ) -> Result<Components, InferenceError>
    where
        F: FnMut(&AdmittedModel, Configuration) -> Result<Box<dyn Model>, InferenceError>,
    {
        let prompt_833 = bundle
            .provider_833
            .evaluated_prompt
            .clone()
            .ok_or(InferenceError::ModelUnavailable)?;
        let prompt_1234 = bundle
            .provider_1234
            .evaluated_prompt
            .clone()
            .ok_or(InferenceError::ModelUnavailable)?;
        let mut load_unless_stopped = |model: &AdmittedModel| {
            if shutdown.load(Ordering::Acquire) {
                return Err(InferenceError::Cancelled);
            }
            let loaded = load(model, config)?;
            if shutdown.load(Ordering::Acquire) {
                return Err(InferenceError::Cancelled);
            }
            Ok(loaded)
        };
        Ok(Components {
            provider_833: profile
                .provider_833
                .then(|| load_unless_stopped(&bundle.provider_833))
                .transpose()?,
            provider_1234: profile
                .provider_1234
                .then(|| load_unless_stopped(&bundle.provider_1234))
                .transpose()?,
            base_encoder: profile
                .base_encoder
                .then(|| load_unless_stopped(&bundle.base_encoder))
                .transpose()?,
            prompt_833,
            prompt_1234,
            #[cfg(any(target_os = "linux", windows))]
            _preparation_slot: bundle.preparation_slot,
            security: SecuritySource::Owned {
                spam_head: bundle.spam_head,
                phishing_head: bundle.phishing_head,
                spam_calibration: bundle.spam_calibration,
                phishing_calibration: bundle.phishing_calibration,
                language: bundle.language,
            },
        })
    }

    /// Internal worker preparation only. A caller must first independently
    /// authenticate authority and recheck current status at use and publication.
    /// No normal-build call site currently exists; preliminary signatures alone
    /// must never be treated as permission to execute a model.
    #[cfg(any(target_os = "linux", windows))]
    #[allow(dead_code)]
    fn start_rechecked(
        owner: RetainedWorkerOwner,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
    ) -> Result<Self, RuntimeError> {
        Self::start_rechecked_with_profile(
            owner,
            config,
            limits,
            budget,
            SelectedModelProfile::FULL,
        )
    }

    #[cfg(any(target_os = "linux", windows))]
    fn start_rechecked_with_profile(
        owner: RetainedWorkerOwner,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        profile: SelectedModelProfile,
    ) -> Result<Self, RuntimeError> {
        let mut binding = owner
            .transfer
            .observation()
            .map_err(|_| RuntimeError::Unavailable)?
            .binding
            .clone();
        binding.profile = profile;
        Self::start_inner_bound_controlled_with_profile(
            move |shutdown| {
                Self::load_rechecked_components_profile(owner, config, shutdown, profile)
            },
            config,
            limits,
            budget,
            Some(Arc::new(binding)),
            profile,
        )
    }

    #[cfg(any(target_os = "linux", windows))]
    #[allow(dead_code)]
    fn load_rechecked_components(
        owner: RetainedWorkerOwner,
        config: Configuration,
        shutdown: &AtomicBool,
    ) -> Result<Components, InferenceError> {
        Self::load_rechecked_components_profile(owner, config, shutdown, SelectedModelProfile::FULL)
    }

    #[cfg(any(target_os = "linux", windows))]
    fn load_rechecked_components_profile(
        owner: RetainedWorkerOwner,
        config: Configuration,
        shutdown: &AtomicBool,
        profile: SelectedModelProfile,
    ) -> Result<Components, InferenceError> {
        Self::load_rechecked_components_with_profile(
            owner,
            config,
            shutdown,
            inference::load,
            profile,
        )
    }

    #[cfg(any(target_os = "linux", windows))]
    #[allow(dead_code)]
    fn load_rechecked_components_with<F>(
        owner: RetainedWorkerOwner,
        config: Configuration,
        shutdown: &AtomicBool,
        load: F,
    ) -> Result<Components, InferenceError>
    where
        F: FnMut(&AdmittedModel, Configuration) -> Result<Box<dyn Model>, InferenceError>,
    {
        Self::load_rechecked_components_with_profile(
            owner,
            config,
            shutdown,
            load,
            SelectedModelProfile::FULL,
        )
    }

    #[cfg(any(target_os = "linux", windows))]
    fn load_rechecked_components_with_profile<F>(
        owner: RetainedWorkerOwner,
        config: Configuration,
        shutdown: &AtomicBool,
        mut load: F,
        profile: SelectedModelProfile,
    ) -> Result<Components, InferenceError>
    where
        F: FnMut(&AdmittedModel, Configuration) -> Result<Box<dyn Model>, InferenceError>,
    {
        let inner = owner
            .transfer
            .checked_inner()
            .map_err(|_| InferenceError::ModelUnavailable)?;
        // Check the entire requested subset before opening any native model.
        if !inner.models.supports(profile) {
            return Err(InferenceError::ModelUnavailable);
        }
        let prompt_833 = Arc::clone(&inner.prompt_833);
        let prompt_1234 = Arc::clone(&inner.prompt_1234);
        let mut load_unless_stopped = |model: &AdmittedModel| {
            if shutdown.load(Ordering::Acquire) {
                return Err(InferenceError::Cancelled);
            }
            let loaded = load(model, config)?;
            if shutdown.load(Ordering::Acquire) {
                return Err(InferenceError::Cancelled);
            }
            Ok(loaded)
        };
        let provider_833 = if profile.provider_833 {
            let snapshot = inner
                .models
                .selected_833()
                .ok_or(InferenceError::ModelUnavailable)?;
            let model = retained_model(snapshot, Some(Arc::clone(&prompt_833)))?;
            Some(load_unless_stopped(&model)?)
        } else {
            None
        };
        let provider_1234 = if profile.provider_1234 {
            let snapshot = inner
                .models
                .selected_1234()
                .ok_or(InferenceError::ModelUnavailable)?;
            let model = retained_model(snapshot, Some(Arc::clone(&prompt_1234)))?;
            Some(load_unless_stopped(&model)?)
        } else {
            None
        };
        let base_encoder = if profile.base_encoder {
            let snapshot = inner
                .models
                .selected_encoder()
                .ok_or(InferenceError::ModelUnavailable)?;
            let model = retained_model(snapshot, None)?;
            Some(load_unless_stopped(&model)?)
        } else {
            None
        };
        Ok(Components {
            provider_833,
            provider_1234,
            base_encoder,
            prompt_833,
            prompt_1234,
            _preparation_slot: None,
            security: SecuritySource::Retained(Box::new(owner)),
        })
    }

    #[cfg(any(test, feature = "synthetic-fixtures"))]
    fn start_inner<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce() -> Result<Components, InferenceError> + Send + 'static,
    {
        Self::start_inner_bound(factory, config, limits, budget, None)
    }

    #[cfg(any(test, feature = "synthetic-fixtures"))]
    fn start_inner_bound<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        execution_binding: Option<Arc<SelectedExecutionBinding>>,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce() -> Result<Components, InferenceError> + Send + 'static,
    {
        Self::start_inner_bound_controlled(
            move |_| factory(),
            config,
            limits,
            budget,
            execution_binding,
        )
    }

    #[cfg(any(test, feature = "synthetic-fixtures"))]
    fn start_inner_bound_controlled<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        execution_binding: Option<Arc<SelectedExecutionBinding>>,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce(&AtomicBool) -> Result<Components, InferenceError> + Send + 'static,
    {
        Self::start_inner_bound_controlled_with_profile(
            factory,
            config,
            limits,
            budget,
            execution_binding,
            SelectedModelProfile::FULL,
        )
    }

    fn start_inner_bound_controlled_with_profile<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        execution_binding: Option<Arc<SelectedExecutionBinding>>,
        profile: SelectedModelProfile,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce(&AtomicBool) -> Result<Components, InferenceError> + Send + 'static,
    {
        if config.device != Device::Cpu || profile.count() == 0 {
            return Err(RuntimeError::InvalidLimits);
        }
        if execution_binding
            .as_ref()
            .is_some_and(|binding| binding.profile != profile)
        {
            return Err(RuntimeError::Unavailable);
        }
        Self::start_worker_controlled(
            move |shutdown| {
                let mut components = factory(shutdown)?;
                if components.profile() != Ok(profile)
                    || [
                        &components.provider_833,
                        &components.provider_1234,
                        &components.base_encoder,
                    ]
                    .into_iter()
                    .flatten()
                    .any(|model| model.effective_device() != Device::Cpu)
                {
                    return Err(InferenceError::ModelUnavailable);
                }
                Ok(move |email: &PreparedEmail, settings, control: &Control| {
                    components.classify(email, settings, control)
                })
            },
            config,
            limits,
            budget,
            execution_binding,
            profile.count(),
        )
    }

    fn start_worker_controlled<F, W>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        execution_binding: Option<Arc<SelectedExecutionBinding>>,
        permit_count: usize,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce(&AtomicBool) -> Result<W, InferenceError> + Send + 'static,
        W: FnMut(&PreparedEmail, Settings, &Control) -> Result<SelectedOutcome, RuntimeError>,
    {
        let permits = (0..permit_count)
            .map(|_| budget.acquire(config))
            .collect::<Result<Vec<_>, _>>()?;
        let (sender, receiver) = mpsc::sync_channel::<SelectedCommand>(limits.queue_capacity);
        let (ready_sender, ready_receiver) = mpsc::sync_channel(1);
        let shutdown = Arc::new(AtomicBool::new(false));
        let active = Arc::new(Mutex::new(None::<Control>));
        let worker_shutdown = Arc::clone(&shutdown);
        let worker_active = Arc::clone(&active);
        thread::Builder::new()
            .name("fdec-selected".into())
            .spawn(move || {
                let _permits = permits;
                let mut classify = match factory(&worker_shutdown) {
                    Ok(classify) => classify,
                    Err(_) => {
                        let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                        return;
                    }
                };
                if worker_shutdown.load(Ordering::Acquire) || ready_sender.send(Ok(())).is_err() {
                    return;
                }
                while let Ok(command) = receiver.recv() {
                    if worker_shutdown.load(Ordering::Acquire) {
                        break;
                    }
                    let job = match command {
                        SelectedCommand::Classify(job) => job,
                        #[cfg(all(
                            target_os = "linux",
                            target_pointer_width = "64",
                            feature = "llama-cpp-shared-lora"
                        ))]
                        SelectedCommand::Recheck(job) => {
                            job.reject();
                            continue;
                        }
                    };
                    if let Ok(mut active) = worker_active.lock() {
                        *active = Some(job.control.clone());
                    } else {
                        break;
                    }
                    let result =
                        if worker_shutdown.load(Ordering::Acquire) || job.control.should_stop() {
                            Err(stopped(&job.control))
                        } else {
                            classify(&job.email, job.settings, &job.control)
                        };
                    if let Ok(mut active) = worker_active.lock() {
                        *active = None;
                    }
                    job.response
                        .send_unbound(result.map_err(SharedRequestError::Runtime));
                }
            })
            .map_err(|_| RuntimeError::Unavailable)?;
        match ready_receiver.recv_timeout(limits.startup_timeout) {
            Ok(result) => result?,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                shutdown.store(true, Ordering::Release);
                return Err(RuntimeError::Timeout);
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => return Err(RuntimeError::Unavailable),
        }
        Ok(Self {
            sender: Some(sender),
            shutdown: Some(shutdown),
            active: Some(active),
            request_timeout: limits.request_timeout,
            execution_binding,
            supports_context_diagnostic: false,
            #[cfg(all(
                target_os = "linux",
                target_pointer_width = "64",
                feature = "llama-cpp-shared-lora"
            ))]
            shared_origin_pid: None,
        })
    }

    pub fn submit(
        &self,
        email: PreparedEmail,
        settings: Settings,
    ) -> Result<SelectedRequest, RuntimeError> {
        self.submit_inner(email, settings, false)
    }

    #[allow(dead_code)]
    pub(crate) fn submit_context_checked(
        &self,
        email: PreparedEmail,
        settings: Settings,
    ) -> Result<SelectedRequest, RuntimeError> {
        if !self.supports_context_diagnostic {
            return Err(RuntimeError::Unavailable);
        }
        self.submit_inner(email, settings, true)
    }

    fn submit_inner(
        &self,
        email: PreparedEmail,
        settings: Settings,
        strict_context: bool,
    ) -> Result<SelectedRequest, RuntimeError> {
        #[cfg(all(
            target_os = "linux",
            target_pointer_width = "64",
            feature = "llama-cpp-shared-lora"
        ))]
        if self
            .shared_origin_pid
            .is_some_and(|pid| pid != std::process::id())
        {
            return Err(RuntimeError::Unavailable);
        }
        if self
            .shutdown
            .as_ref()
            .is_none_or(|value| value.load(Ordering::Acquire))
        {
            return Err(RuntimeError::Unavailable);
        }
        if email.subject_truncated()
            || email.body_truncated()
            || email.subject().len().saturating_add(email.body().len()) > MAX_MESSAGE_BYTES
        {
            return Err(RuntimeError::InputRejected);
        }
        let deadline = Instant::now()
            .checked_add(self.request_timeout)
            .ok_or(RuntimeError::InvalidLimits)?;
        let control = Control::new(deadline);
        let (response, receiver) = mpsc::sync_channel(1);
        let receipt_marker = self.execution_binding.as_ref().map(|_| Arc::new(()));
        let request_input = if self.execution_binding.is_some() {
            Some(input_digest(&email).ok_or(RuntimeError::InputRejected)?)
        } else {
            None
        };
        self.sender
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?
            .try_send(SelectedCommand::Classify(SelectedJob {
                email,
                settings,
                control: control.clone(),
                strict_context,
                response: SelectedJobResponse::Ordinary(response),
            }))
            .map_err(|error| match error {
                mpsc::TrySendError::Full(_) => RuntimeError::Busy,
                mpsc::TrySendError::Disconnected(_) => RuntimeError::Unavailable,
            })?;
        Ok(SelectedRequest {
            receiver,
            control,
            deadline,
            execution_binding: self.execution_binding.clone(),
            receipt_marker,
            receipt_taken: false,
            input_digest: request_input,
        })
    }
}
impl Drop for SelectedRuntime {
    fn drop(&mut self) {
        #[cfg(all(
            target_os = "linux",
            target_pointer_width = "64",
            feature = "llama-cpp-shared-lora"
        ))]
        if self
            .shared_origin_pid
            .is_some_and(|pid| pid != std::process::id())
        {
            if let Some(value) = self.sender.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.shutdown.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.active.take() {
                std::mem::forget(value);
            }
            return;
        }
        if let Some(shutdown) = &self.shutdown {
            shutdown.store(true, Ordering::Release);
        }
        if let Some(active) = &self.active
            && let Ok(active) = active.lock()
            && let Some(control) = active.as_ref()
        {
            control.cancel();
        }
    }
}

pub struct SelectedRequest {
    receiver: mpsc::Receiver<Result<SelectedOutcome, SharedRequestError>>,
    control: Control,
    deadline: Instant,
    execution_binding: Option<Arc<SelectedExecutionBinding>>,
    receipt_marker: Option<Arc<()>>,
    receipt_taken: bool,
    input_digest: Option<[u8; 32]>,
}

/// A unique, non-cloneable receipt for one selected request.
/// Keep it with the exact captured input until the request is consumed. It is
/// not an admission, a grant, or a publication fence.
///
/// ```compile_fail
/// fn duplicate(receipt: fdemailclassifier_core::runtime::selected::SelectedRequestReceipt) {
///     let _ = receipt.clone();
/// }
/// ```
pub struct SelectedRequestReceipt {
    marker: Arc<()>,
}

/// A successful selected-worker output, still requiring its matching receipt.
/// Fields are private and this value cannot be cloned or constructed externally.
///
/// ```compile_fail
/// fn forge() -> fdemailclassifier_core::runtime::selected::BoundClassification {
///     fdemailclassifier_core::runtime::selected::BoundClassification {}
/// }
/// ```
pub struct BoundClassification {
    classification: Classification,
    execution_binding: Arc<SelectedExecutionBinding>,
    marker: Arc<()>,
    input_digest: [u8; 32],
}

/// A result matched to its one-time request receipt and exact prepared input.
/// It does not establish trusted issuer, current status, use rights or atomic
/// publication. It deliberately has no public constructor or clone operation.
/// This object can be inspected repeatedly; the caller must separately enforce
/// one-time publication and recheck cancellation, lease and current authority.
///
/// ```compile_fail
/// fn duplicate(value: fdemailclassifier_core::runtime::selected::ReceiptBoundClassification) {
///     let _ = value.clone();
/// }
/// ```
pub struct ReceiptBoundClassification {
    result: BoundClassification,
}

impl SelectedRequestReceipt {
    /// Consume both receipt and output; a mismatch cannot be retried with them.
    /// The caller must independently associate `input` with the intended mail
    /// lease. Matching input alone is not a substitute for that association.
    pub fn bind(
        self,
        result: BoundClassification,
        input: &PreparedEmail,
    ) -> Result<ReceiptBoundClassification, RuntimeError> {
        if !Arc::ptr_eq(&self.marker, &result.marker)
            || input_digest(input) != Some(result.input_digest)
        {
            return Err(RuntimeError::InputRejected);
        }
        Ok(ReceiptBoundClassification { result })
    }
}

impl ReceiptBoundClassification {
    /// Classification produced by this selected worker for the bound request.
    pub fn classification(&self) -> &Classification {
        &self.result.classification
    }

    /// Compare the result's bundle identities with a newly checked observation.
    /// This does not establish the observation's trust, freshness or legal
    /// authority; the caller must verify those at its publication boundary.
    /// Matching also relies on the future admission constructor binding the
    /// bundle's native components to the same immutable identities.
    pub fn matches_observation(&self, observation: &PreliminaryVerifiedUse<'_>) -> bool {
        self.matches_observation_with_profile(observation, SelectedModelProfile::FULL)
    }

    /// Also require the exact host-expected role subset for a partial profile.
    /// The caller still owns authority, freshness and publication checks.
    pub fn matches_observation_with_profile(
        &self,
        observation: &PreliminaryVerifiedUse<'_>,
        profile: SelectedModelProfile,
    ) -> bool {
        let mut expected = SelectedExecutionBinding::from_observation(observation);
        expected.profile = profile;
        self.result.execution_binding.matches(&expected)
    }
}

/// A shareable cancellation signal for one selected request.
///
/// Clones refer to the same request and may be sent to another thread while
/// the request is being awaited. Dropping a handle does not cancel it.
/// Cancellation is idempotent and does not affect any other request.
#[derive(Clone)]
pub struct SelectedCancellationHandle {
    control: Control,
}

impl SelectedCancellationHandle {
    /// Request cancellation. A result already returned cannot be retracted.
    pub fn cancel(&self) {
        self.control.cancel();
    }
}

impl SelectedRequest {
    /// Take the receipt once, before moving this request to a waiter.
    pub fn take_receipt(&mut self) -> Option<SelectedRequestReceipt> {
        if self.receipt_taken {
            return None;
        }
        self.receipt_taken = true;
        self.receipt_marker
            .as_ref()
            .map(|marker| SelectedRequestReceipt {
                marker: Arc::clone(marker),
            })
    }

    /// Obtain a handle that remains usable after this request is moved to a waiter.
    ///
    /// ```no_run
    /// use fdemailclassifier_core::runtime::selected::SelectedRequest;
    ///
    /// fn cancel_from_another_thread(request: SelectedRequest) {
    ///     let cancellation = request.cancellation_handle();
    ///     let thread = std::thread::spawn(move || cancellation.cancel());
    ///     let _result = request.wait_classification();
    ///     thread.join().unwrap();
    /// }
    /// ```
    pub fn cancellation_handle(&self) -> SelectedCancellationHandle {
        SelectedCancellationHandle {
            control: self.control.clone(),
        }
    }

    pub fn cancel(&self) {
        self.control.cancel();
    }
    pub fn wait(self) -> Result<SelectedOutcome, RuntimeError> {
        self.wait_inner()
    }

    /// Wait for this request and assemble an advisory v1 classification.
    /// The result does not authorize or perform any mailbox action.
    pub fn wait_classification(self) -> Result<Classification, RuntimeError> {
        let output = self.wait_inner()?;
        let classification = classifier::compose_selected_profile(
            output.general_available().then_some(&output.general),
            Some(output.spam),
            Some(output.phishing),
        )
        .ok_or(RuntimeError::ClassificationFailed)?;
        if self.control.should_stop() {
            return Err(stopped(&self.control));
        }
        Ok(classification)
    }

    /// Wait once for a successful worker result bound to this session and input.
    /// A synthetic or legacy session with no execution binding fails closed.
    /// Once returned, cancellation cannot retract a result already handed out.
    pub fn wait_bound_classification(self) -> Result<BoundClassification, RuntimeError> {
        let binding = self
            .execution_binding
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?;
        let marker = self
            .receipt_marker
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?;
        let digest = self.input_digest.ok_or(RuntimeError::Unavailable)?;
        let output = self.wait_inner()?;
        let classification = classifier::compose_selected_profile(
            output.general_available().then_some(&output.general),
            Some(output.spam),
            Some(output.phishing),
        )
        .ok_or(RuntimeError::ClassificationFailed)?;
        if self.control.should_stop() {
            return Err(stopped(&self.control));
        }
        Ok(BoundClassification {
            classification,
            execution_binding: Arc::clone(binding),
            marker: Arc::clone(marker),
            input_digest: digest,
        })
    }

    #[allow(dead_code)]
    pub(crate) fn wait_context_checked(self) -> Result<SelectedOutcome, SharedRequestError> {
        self.wait_inner_typed()
    }

    fn wait_inner(&self) -> Result<SelectedOutcome, RuntimeError> {
        self.wait_inner_typed().map_err(|error| match error {
            SharedRequestError::NativeContextLimit => RuntimeError::ClassificationFailed,
            SharedRequestError::Runtime(error) => error,
        })
    }

    fn wait_inner_typed(&self) -> Result<SelectedOutcome, SharedRequestError> {
        loop {
            if self.control.should_stop() {
                return Err(stopped(&self.control).into());
            }
            let wait = self
                .deadline
                .saturating_duration_since(Instant::now())
                .min(Duration::from_millis(10));
            match self.receiver.recv_timeout(wait) {
                Ok(result) => {
                    return if self.control.should_stop() {
                        Err(stopped(&self.control).into())
                    } else {
                        result
                    };
                }
                Err(mpsc::RecvTimeoutError::Timeout) => continue,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    return Err(RuntimeError::Unavailable.into());
                }
            }
        }
    }
}
impl Drop for SelectedRequest {
    fn drop(&mut self) {
        self.control.cancel();
    }
}

#[cfg(test)]
mod tests;

#[cfg(all(
    test,
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub(crate) use tests::test_plain_runtime_for_recheck;
