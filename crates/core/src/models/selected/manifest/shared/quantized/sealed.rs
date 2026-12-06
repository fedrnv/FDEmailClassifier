//! Preliminary derivative preparation; neither model admission nor provenance proof.
//!
//! A separately signed use grant binds the exact record bytes. Its assertions
//! about quantization and derivation still require independent verification.
use super::super::*;
use crate::models::selected::manifest::{
    LanguageCandidate,
    use_authority::{OwnedSignedUse, SignedUseInputs},
};
use serde::Deserialize;

const MAX_RECORD_BYTES: usize = 4096;

/// A fresh host observation of both signed uses. Ownership does not establish
/// issuer trust, clock reliability or current status.
pub(crate) struct OwnedUsePair {
    original: OwnedSignedUse,
    derivative: OwnedSignedUse,
}

#[allow(dead_code)] // Constructed by a future trusted internal host source.
impl OwnedUsePair {
    pub(crate) fn new(original: OwnedSignedUse, derivative: OwnedSignedUse) -> Self {
        Self {
            original,
            derivative,
        }
    }
}

pub(crate) trait UsePair {
    fn inputs(&self) -> (SignedUseInputs<'_>, SignedUseInputs<'_>);
}

impl UsePair for OwnedUsePair {
    fn inputs(&self) -> (SignedUseInputs<'_>, SignedUseInputs<'_>) {
        (self.original.inputs(), self.derivative.inputs())
    }
}

impl UsePair for (SignedUseInputs<'_>, SignedUseInputs<'_>) {
    fn inputs(&self) -> (SignedUseInputs<'_>, SignedUseInputs<'_>) {
        fn borrow<'a>(input: &'a SignedUseInputs<'_>) -> SignedUseInputs<'a> {
            SignedUseInputs {
                issuer_public_key: input.issuer_public_key,
                grant_bytes: input.grant_bytes,
                grant_signature: input.grant_signature,
                status_bytes: input.status_bytes,
                status_signature: input.status_signature,
                context: input.context,
            }
        }
        (borrow(&self.0), borrow(&self.1))
    }
}

// Reproduce a malicious descendant module's access to ancestor-private fields.
// Preparation must reconstruct and compare the signed manifest mapping.
#[cfg(test)]
pub(crate) fn test_forge_original_base(
    selected: &mut ManifestSelection,
    digest: ModelDigest,
    size: u64,
) {
    selected.identities.base_encoder = digest;
    selected.sizes[2] = size;
}

#[cfg(test)]
pub(crate) fn test_forge_original_adapter(
    selected: &mut SharedSelection<'_>,
    digest: ModelDigest,
    size: u64,
) {
    selected.adapters[0] = FileIdentity { digest, size };
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum QuantizedFormat {
    Q8_0,
    Q4KM,
    Q5KM,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct IdentityRecord {
    sha256: String,
    size: u64,
}

impl IdentityRecord {
    fn identity(&self) -> Result<FileIdentity, RegistryError> {
        if self.size == 0 {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(FileIdentity {
            digest: ModelDigest::parse(&self.sha256)
                .map_err(|_| RegistryError::ValidationRejected)?,
            size: self.size,
        })
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct DerivativeRecord {
    schema: String,
    original_manifest_sha256: String,
    original_base: IdentityRecord,
    derivative: IdentityRecord,
    format: String,
    adapter_833: IdentityRecord,
    adapter_1234: IdentityRecord,
}

fn same(a: FileIdentity, b: FileIdentity) -> bool {
    a.digest == b.digest && a.size == b.size
}

// Both grants must be evaluated using exactly the same host trust observation.
fn matching_contexts(original: &SignedUseInputs<'_>, derivative: &SignedUseInputs<'_>) -> bool {
    let a = original.context;
    let b = derivative.context;
    original.issuer_public_key == derivative.issuer_public_key
        && original.status_bytes == derivative.status_bytes
        && original.status_signature == derivative.status_signature
        && a.description_digest == b.description_digest
        && a.installation_digest == b.installation_digest
        && a.status_digest == b.status_digest
        && a.minimum_status_revision == b.minimum_status_revision
        && a.now_utc_seconds == b.now_utc_seconds
        && a.maximum_status_age_seconds == b.maximum_status_age_seconds
        && a.maximum_grant_lifetime_seconds == b.maximum_grant_lifetime_seconds
}

/// No file handles, native entry point or model-use authorization are exposed.
#[allow(dead_code)]
pub(crate) struct QuantizedPrepared {
    inner: Option<QuantizedInner>,
    pid: u32,
}

struct QuantizedInner {
    base: Arc<SealedSnapshot>,
    adapters: [Option<Arc<SealedSnapshot>>; 2],
    source: FileIdentity,
    derivative: FileIdentity,
    format: QuantizedFormat,
    adapter_identities: [FileIdentity; 2],
    profile: SelectedModelProfile,
    candidate: PreliminaryLanguageBoundCandidate,
    binding: SelectedExecutionBinding,
    record_digest: ModelDigest,
    derivative_grant: ModelDigest,
    derivative_grant_id: ModelDigest,
    derivative_evidence: ModelDigest,
    observed: bool,
}

/// Internal identity of an exact derivative candidate, not an execution
/// result, current authority, public admission or publication fence. Fields
/// are private, and comparison is possible only through a fresh paired recheck.
pub(crate) struct QuantizedExecutionIdentity {
    original: SelectedExecutionBinding,
    source: FileIdentity,
    derivative: FileIdentity,
    adapters: [FileIdentity; 2],
    format: QuantizedFormat,
    profile: SelectedModelProfile,
    record_digest: ModelDigest,
    derivative_grant: ModelDigest,
    derivative_grant_id: ModelDigest,
    derivative_evidence: ModelDigest,
    pid: u32,
}

impl QuantizedExecutionIdentity {
    fn matches(&self, other: &Self) -> bool {
        self.pid == std::process::id()
            && self.pid == other.pid
            && self.original.matches(&other.original)
            && same(self.source, other.source)
            && same(self.derivative, other.derivative)
            && same(self.adapters[0], other.adapters[0])
            && same(self.adapters[1], other.adapters[1])
            && self.format == other.format
            && self.profile == other.profile
            && self.record_digest == other.record_digest
            && self.derivative_grant == other.derivative_grant
            && self.derivative_grant_id == other.derivative_grant_id
            && self.derivative_evidence == other.derivative_evidence
    }
}

fn validate_retained_identity(inner: &QuantizedInner) -> Result<(), RegistryError> {
    fn check(snapshot: &SealedSnapshot, id: FileIdentity) -> Result<(), RegistryError> {
        if snapshot.digest() != id.digest
            || std::fs::metadata(snapshot.path())
                .map_err(|_| RegistryError::Unavailable)?
                .len()
                != id.size
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(())
    }
    check(&inner.base, inner.derivative)?;
    let wanted = [inner.profile.provider_833(), inner.profile.provider_1234()];
    if inner.adapters.each_ref().map(Option::is_some) != wanted {
        return Err(RegistryError::IntegrityMismatch);
    }
    for (snapshot, id) in inner.adapters.iter().zip(inner.adapter_identities) {
        if let Some(snapshot) = snapshot {
            check(snapshot, id)?;
        }
    }
    Ok(())
}

#[cfg(test)]
std::thread_local! {
    static TEST_IDENTITY_PANIC: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

#[cfg(test)]
pub(crate) fn test_panic_during_identity() {
    TEST_IDENTITY_PANIC.with(|value| value.set(true));
}

#[allow(dead_code)] // Consumed by shared role operations when that feature is enabled.
struct RunObservation {
    revision: u64,
    digest: ModelDigest,
    checked_at: u64,
    revision_floor: u64,
}

impl Drop for QuantizedPrepared {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(inner) = self.inner.take() {
                std::mem::forget(inner);
            }
        }
    }
}

#[allow(dead_code)]
impl SharedSelection<'_> {
    pub(crate) fn prepare_quantized(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        original: &SignedUseInputs<'_>,
        derivative_use: &SignedUseInputs<'_>,
        record_bytes: &[u8],
        profile: SelectedModelProfile,
    ) -> Result<QuantizedPrepared, RegistryError> {
        if !registry.shared_model_snapshots || record_bytes.len() > MAX_RECORD_BYTES {
            return Err(RegistryError::InvalidConfiguration);
        }
        let record: DerivativeRecord =
            serde_json::from_slice(record_bytes).map_err(|_| RegistryError::ValidationRejected)?;
        // Reconstruct from the original signed manifest bytes: parent-module
        // fields are visible here and therefore are not themselves a witness.
        let selected = self.original_selection(description, original)?;
        let trusted = SharedSelection::from_selection(&selected, &self.manifest_bytes)?;
        let record_digest = ModelDigest(Sha256::digest(record_bytes).into());
        let source = record.original_base.identity()?;
        let derivative = record.derivative.identity()?;
        let adapters = [
            record.adapter_833.identity()?,
            record.adapter_1234.identity()?,
        ];
        let format = match record.format.as_str() {
            "Q8_0" => QuantizedFormat::Q8_0,
            "Q4_K_M" => QuantizedFormat::Q4KM,
            "Q5_K_M" => QuantizedFormat::Q5KM,
            _ => return Err(RegistryError::ValidationRejected),
        };
        if record.schema != "fdec-quantized-shared-lineage/v1"
            || ModelDigest::parse(&record.original_manifest_sha256)
                .map_err(|_| RegistryError::ValidationRejected)?
                != selected.manifest_digest
            || !same(
                source,
                FileIdentity {
                    digest: selected.identities.base_encoder,
                    size: selected.sizes[2],
                },
            )
            || !same(adapters[0], trusted.adapters[0])
            || !same(adapters[1], trusted.adapters[1])
            || derivative.digest == source.digest
            || adapters
                .iter()
                .any(|adapter| adapter.digest == derivative.digest)
            || original.context.manifest_digest != selected.manifest_digest
            || original.context.description_digest != selected.description_digest
            || derivative_use.context.manifest_digest != record_digest
            || !matching_contexts(original, derivative_use)
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let language = &selected.identities.language;
        let original_details = original.verified_language_details(language)?;
        let derivative_details = derivative_use.verified_language_details(language)?;
        if original_details.grant_id == derivative_details.grant_id {
            return Err(RegistryError::ValidationRejected);
        }
        // All original model files are verified by streaming; only small
        // metadata is retained. The public nonempty role profile is unchanged.
        let metadata = registry.prepare_with_model_mask(
            &selected.identities,
            description,
            selected.description_digest,
            selected.sizes,
            [false; 3],
        )?;
        let candidate = PreliminaryLanguageBoundCandidate {
            candidate: LanguageCandidate::Profiled(Box::new(metadata)),
            manifest_digest: selected.manifest_digest,
            description_digest: selected.description_digest,
            installation_digest: original.context.installation_digest,
            issuer_public_key: *original.issuer_public_key,
            grant_digest: original_details.grant_digest,
            native_preparation_active: std::sync::atomic::AtomicBool::new(false),
            origin_pid: std::process::id(),
        };
        let observation = candidate.observe_verified_use(original)?;
        let binding = SelectedExecutionBinding::from_observation(&observation);
        let seal = |identity: FileIdentity| -> Result<Arc<SealedSnapshot>, RegistryError> {
            let snapshot = registry
                .cache
                .prepare_with_storage(identity.digest, "gguf", true)?
                .snapshot;
            if u64::try_from(snapshot.bytes().len()).ok() != Some(identity.size) {
                return Err(RegistryError::IntegrityMismatch);
            }
            Ok(Arc::new(snapshot.seal_for_native()?))
        };
        let base = seal(derivative)?;
        let wanted = [profile.provider_833(), profile.provider_1234()];
        let mut retained = [None, None];
        for index in 0..2 {
            if wanted[index] {
                retained[index] = Some(seal(adapters[index])?);
            }
        }
        let mut prepared = QuantizedPrepared {
            inner: Some(QuantizedInner {
                base,
                adapters: retained,
                source,
                derivative,
                format,
                adapter_identities: adapters,
                profile,
                candidate,
                binding,
                record_digest,
                derivative_grant: derivative_details.grant_digest,
                derivative_grant_id: derivative_details.grant_id,
                derivative_evidence: derivative_details.evidence_digest,
                observed: false,
            }),
            pid: std::process::id(),
        };
        prepared.recheck(original, derivative_use)?;
        Ok(prepared)
    }
}

#[allow(dead_code)]
impl QuantizedPrepared {
    pub(crate) fn origin_pid(&self) -> u32 {
        self.pid
    }
    pub(crate) fn recheck(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        self.recheck_observation(original, derivative).map(|_| ())
    }

    fn recheck_observation(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<RunObservation, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let inner = self.inner.as_mut().ok_or(RegistryError::Unavailable)?;
        inner.observed = false;
        if !matching_contexts(original, derivative)
            || derivative.context.manifest_digest != inner.record_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let observed = inner.candidate.observe_verified_use(original)?;
        if !inner
            .binding
            .matches(&SelectedExecutionBinding::from_observation(&observed))
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let details = derivative.verified_language_details(inner.candidate.language())?;
        if details.grant_digest != inner.derivative_grant
            || details.grant_id != inner.derivative_grant_id
            || details.evidence_digest != inner.derivative_evidence
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let observation = RunObservation {
            revision: observed.details.status_revision,
            digest: observed.details.status_digest,
            checked_at: original.context.now_utc_seconds,
            revision_floor: original.context.minimum_status_revision,
        };
        inner.observed = true;
        Ok(observation)
    }

    pub(crate) fn checked(&self) -> Result<QuantizedChecked<'_>, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
        if !inner.observed {
            return Err(RegistryError::Unavailable);
        }
        Ok(QuantizedChecked {
            inner,
            pid: self.pid,
        })
    }

    /// Capture a distinct internal identity after verifying both uses and the
    /// actual retained derivative and selected adapters. The host still owns
    /// trust, freshness, rollback protection and publication authorization.
    pub(crate) fn execution_identity(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<QuantizedExecutionIdentity, RegistryError> {
        self.refresh_identity(original, derivative, None)
    }

    /// Compare only after a fresh paired recheck. Failure invalidates the
    /// checked observation; it does not revoke an already delivered result.
    pub(crate) fn recheck_identity(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        expected: &QuantizedExecutionIdentity,
    ) -> Result<(), RegistryError> {
        self.refresh_identity(original, derivative, Some(expected))
            .map(|_| ())
    }

    fn refresh_identity(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        expected: Option<&QuantizedExecutionIdentity>,
    ) -> Result<QuantizedExecutionIdentity, RegistryError> {
        let pid = std::process::id();
        if self.pid != pid {
            return Err(RegistryError::Unavailable);
        }
        if expected.is_some_and(|identity| identity.pid != pid) {
            if let Some(inner) = self.inner.as_mut() {
                inner.observed = false;
            }
            return Err(RegistryError::Unavailable);
        }
        self.recheck(original, derivative)?;
        let inner = self.inner.as_mut().ok_or(RegistryError::Unavailable)?;
        // Keep the candidate invalid through validation and comparison, also
        // if unwinding occurs. Only the successful path restores observation.
        inner.observed = false;
        #[cfg(test)]
        if TEST_IDENTITY_PANIC.with(|value| value.replace(false)) {
            panic!("synthetic identity validation panic");
        }
        validate_retained_identity(inner)?;
        let identity = QuantizedExecutionIdentity {
            original: inner.binding.clone(),
            source: inner.source,
            derivative: inner.derivative,
            adapters: inner.adapter_identities,
            format: inner.format,
            profile: inner.profile,
            record_digest: inner.record_digest,
            derivative_grant: inner.derivative_grant,
            derivative_grant_id: inner.derivative_grant_id,
            derivative_evidence: inner.derivative_evidence,
            pid,
        };
        if expected.is_some_and(|value| !identity.matches(value)) {
            return Err(RegistryError::IntegrityMismatch);
        }
        inner.observed = true;
        Ok(identity)
    }

    #[cfg(test)]
    pub(crate) fn test_forge_retained_derivative(&mut self, digest: ModelDigest) {
        self.inner.as_mut().unwrap().derivative.digest = digest;
    }

    #[cfg(test)]
    pub(crate) fn test_forge_retained_shape(&mut self, case: u8, digest: ModelDigest) {
        let inner = self.inner.as_mut().unwrap();
        match case {
            1 => inner.derivative.size += 1,
            2 => inner.adapter_identities[0].digest = digest,
            3 => inner.adapter_identities[0].size += 1,
            4 => inner.adapters[0] = None,
            _ => panic!("unknown synthetic retained shape"),
        }
    }

    #[cfg(all(
        test,
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    pub(crate) fn test_forge_retained_size(&mut self) {
        self.inner.as_mut().unwrap().derivative.size += 1;
    }

    /// Opens a private native owner only after both point-in-time checks. The
    /// caller still supplies current trust inputs; no result is an admission.
    #[cfg(feature = "llama-cpp-shared-lora")]
    pub(crate) fn open_native<'a>(
        &'a mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        config: crate::inference::Configuration,
        control: &crate::inference::Control,
    ) -> Result<QuantizedNativeSession<'a>, SharedOpenError> {
        use crate::inference::InferenceError;
        self.recheck(original, derivative)?;
        if control.should_stop() {
            return Err(SharedOpenError::Native(InferenceError::Cancelled));
        }
        let (prompts, security) = {
            let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
            let snapshot = &inner.candidate.candidate;
            let load = |role: usize, component: Component, expected: ModelDigest| {
                let part = snapshot
                    .component(component)
                    .ok_or(RegistryError::Unavailable)?;
                let prompt =
                    crate::classifier::EvaluatedPrompt::from_json(part.bytes(), &expected.to_hex())
                        .map_err(|_| RegistryError::ValidationRejected)?;
                Ok::<_, RegistryError>(BoundGeneralPrompt { role, prompt })
            };
            let prompts = [
                if inner.profile.provider_833() {
                    Some(load(
                        0,
                        Component::Prompt833,
                        snapshot.prompt_833_canonical(),
                    )?)
                } else {
                    None
                },
                if inner.profile.provider_1234() {
                    Some(load(
                        1,
                        Component::Prompt1234,
                        snapshot.prompt_1234_canonical(),
                    )?)
                } else {
                    None
                },
            ];
            let security = if inner.profile.base_encoder() {
                Some(SharedSecurity::parse(snapshot, inner.candidate.language())?)
            } else {
                None
            };
            (prompts, security)
        };
        let inputs = self.native_inputs()?;
        let group = crate::inference::open_quantized_shared_native_group(inputs, config, control)
            .map_err(SharedOpenError::Native)?;
        if control.should_stop() {
            return Err(SharedOpenError::Native(InferenceError::Cancelled));
        }
        self.recheck(original, derivative)?;
        #[cfg(all(test, feature = "synthetic-fixtures"))]
        if TEST_CANCEL_AFTER_RECHECK.swap(false, std::sync::atomic::Ordering::SeqCst) {
            control.cancel();
        }
        if control.should_stop() {
            return Err(SharedOpenError::Native(InferenceError::Cancelled));
        }
        Ok(QuantizedNativeSession {
            group,
            prepared: self,
            prompts,
            security,
        })
    }

    #[cfg(feature = "llama-cpp-shared-lora")]
    fn native_inputs(&mut self) -> Result<QuantizedNativeInputs<'_>, RegistryError> {
        use crate::inference::AdmittedModel;
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
        if !inner.observed {
            return Err(RegistryError::Unavailable);
        }
        if inner.adapters.each_ref().map(Option::is_some)
            != [inner.profile.provider_833(), inner.profile.provider_1234()]
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let model =
            |snapshot: &SealedSnapshot, id: FileIdentity| -> Result<AdmittedModel, RegistryError> {
                if snapshot.digest() != id.digest
                    || std::fs::metadata(snapshot.path())
                        .map_err(|_| RegistryError::Unavailable)?
                        .len()
                        != id.size
                {
                    return Err(RegistryError::IntegrityMismatch);
                }
                Ok(AdmittedModel {
                    path: snapshot.path.clone(),
                    lease: snapshot._lease.clone(),
                    evaluated_prompt: None,
                })
            };
        let base = model(&inner.base, inner.derivative)?;
        let first = inner.adapters[0]
            .as_deref()
            .map(|s| model(s, inner.adapter_identities[0]))
            .transpose()?;
        let second = inner.adapters[1]
            .as_deref()
            .map(|s| model(s, inner.adapter_identities[1]))
            .transpose()?;
        let security = inner.profile.base_encoder();
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        Ok(QuantizedNativeInputs {
            base,
            first,
            second,
            security,
            pid: self.pid,
            _prepared: std::marker::PhantomData,
        })
    }
}

#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
static TEST_CANCEL_AFTER_RECHECK: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
static TEST_PANIC_BEFORE_DECISION: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_panic_before_security_decision() {
    TEST_PANIC_BEFORE_DECISION.store(true, std::sync::atomic::Ordering::SeqCst);
}

#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) fn test_cancel_after_recheck() {
    TEST_CANCEL_AFTER_RECHECK.store(true, std::sync::atomic::Ordering::SeqCst);
}

/// A separate private one-use token, never constructible as the F16 token.
#[cfg(feature = "llama-cpp-shared-lora")]
pub(crate) struct QuantizedNativeInputs<'a> {
    base: crate::inference::AdmittedModel,
    first: Option<crate::inference::AdmittedModel>,
    second: Option<crate::inference::AdmittedModel>,
    security: bool,
    pid: u32,
    _prepared: std::marker::PhantomData<&'a mut QuantizedPrepared>,
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl QuantizedNativeInputs<'_> {
    pub(crate) fn into_models(
        self,
    ) -> Result<
        (
            crate::inference::AdmittedModel,
            Option<crate::inference::AdmittedModel>,
            Option<crate::inference::AdmittedModel>,
            bool,
        ),
        crate::inference::InferenceError,
    > {
        if self.pid != std::process::id() {
            std::mem::forget(self);
            return Err(crate::inference::InferenceError::BackendUnavailable);
        }
        Ok((self.base, self.first, self.second, self.security))
    }
}

#[cfg(feature = "llama-cpp-shared-lora")]
#[allow(dead_code)]
pub(crate) struct QuantizedNativeSession<'a> {
    group: crate::inference::SharedNativeGroup,
    prepared: &'a mut QuantizedPrepared,
    prompts: [Option<BoundGeneralPrompt>; 2],
    security: Option<SharedSecurity>,
}

#[cfg(feature = "llama-cpp-shared-lora")]
struct SharedSecurity {
    spam: crate::classifier::security::SecurityHead,
    phishing: crate::classifier::security::SecurityHead,
    spam_calibration: crate::classifier::security::SecurityCalibration,
    phishing_calibration: crate::classifier::security::SecurityCalibration,
    language: String,
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl SharedSecurity {
    fn parse(snapshot: &LanguageCandidate, language: &str) -> Result<Self, RegistryError> {
        use crate::classifier::security::{SecurityCalibration, SecurityHead, Specialist};
        if snapshot.language() != language {
            return Err(RegistryError::IntegrityMismatch);
        }
        let head = |role: Component| {
            let part = snapshot.component(role).ok_or(RegistryError::Unavailable)?;
            SecurityHead::from_safetensors(part.bytes(), &part.digest().to_hex())
                .map_err(|_| RegistryError::ValidationRejected)
        };
        let spam = head(Component::SpamHead)?;
        let phishing = head(Component::PhishingHead)?;
        let calibration = |role: Component, head: &SecurityHead, specialist| {
            let part = snapshot.component(role).ok_or(RegistryError::Unavailable)?;
            SecurityCalibration::from_json(
                part.bytes(),
                &part.digest().to_hex(),
                head,
                specialist,
                language,
            )
            .map_err(|_| RegistryError::ValidationRejected)
        };
        let spam_calibration = calibration(Component::SpamCalibration, &spam, Specialist::Spam)?;
        let phishing_calibration = calibration(
            Component::PhishingCalibration,
            &phishing,
            Specialist::Phishing,
        )?;
        Ok(Self {
            spam,
            phishing,
            spam_calibration,
            phishing_calibration,
            language: language.to_owned(),
        })
    }
}

/// Constructed only from the retained candidate, binding the role to its own
/// canonical prompt. This is not an authorization or a public role handle.
#[cfg(feature = "llama-cpp-shared-lora")]
pub(crate) struct BoundGeneralPrompt {
    role: usize,
    prompt: crate::classifier::EvaluatedPrompt,
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl BoundGeneralPrompt {
    pub(crate) fn role(&self) -> usize {
        self.role
    }
    pub(crate) fn prompt(&self) -> &crate::classifier::EvaluatedPrompt {
        &self.prompt
    }
}

#[cfg(feature = "llama-cpp-shared-lora")]
#[derive(Debug)]
#[allow(dead_code)] // Details are retained for the eventual internal consumer.
pub(crate) enum QuantizedRunError {
    Verification(RegistryError),
    Classifier(crate::classifier::ClassifyError),
    NativeContextLimit,
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl From<crate::classifier::ClassifyError> for QuantizedRunError {
    fn from(error: crate::classifier::ClassifyError) -> Self {
        Self::Classifier(error)
    }
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl From<crate::classifier::StrictClassifyError> for QuantizedRunError {
    fn from(error: crate::classifier::StrictClassifyError) -> Self {
        match error {
            crate::classifier::StrictClassifyError::NativeContextLimit => Self::NativeContextLimit,
            crate::classifier::StrictClassifyError::Other(error) => Self::Classifier(error),
        }
    }
}

#[cfg(feature = "llama-cpp-shared-lora")]
struct InvalidateOnFailure<'a> {
    prepared: &'a mut QuantizedPrepared,
    completed: bool,
}

#[cfg(feature = "llama-cpp-shared-lora")]
impl Drop for InvalidateOnFailure<'_> {
    fn drop(&mut self) {
        if !self.completed
            && self.prepared.pid == std::process::id()
            && let Some(inner) = self.prepared.inner.as_mut()
        {
            inner.observed = false;
        }
    }
}

#[cfg(feature = "llama-cpp-shared-lora")]
#[allow(dead_code)]
impl QuantizedNativeSession<'_> {
    #[cfg(all(test, feature = "synthetic-fixtures"))]
    pub(crate) fn test_forge_retained_size(&mut self) {
        self.prepared.test_forge_retained_size();
    }

    /// Recheck both current uses and the exact retained derivative against a
    /// worker-owned identity. This is not a publication or authority fence.
    pub(crate) fn recheck_identity(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        expected: &QuantizedExecutionIdentity,
    ) -> Result<(), RegistryError> {
        self.prepared
            .recheck_identity(original, derivative, expected)
    }

    /// Recheck current supplied documents. The host still owns trust and
    /// freshness; this does not fence any later publication.
    pub(crate) fn recheck_current(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        self.prepared.recheck(original, derivative)
    }
    // The host must supply trusted, fresh observations; these point-in-time
    // checks cannot prevent revocation after return or authorize publication.
    fn run_checked<T, F, G, R, E>(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
        operation: G,
    ) -> Result<T, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
        G: FnOnce(
            &mut crate::inference::SharedNativeGroup,
            &[Option<BoundGeneralPrompt>; 2],
        ) -> Result<T, E>,
        E: Into<QuantizedRunError>,
    {
        let stopped =
            || QuantizedRunError::Classifier(crate::classifier::ClassifyError::Interrupted);
        let mut guard = InvalidateOnFailure {
            prepared: &mut *self.prepared,
            completed: false,
        };
        if control.should_stop() {
            return Err(stopped());
        }
        let before = guard
            .prepared
            .recheck_observation(original, derivative)
            .map_err(QuantizedRunError::Verification)?;
        if control.should_stop() {
            return Err(stopped());
        }
        let result = operation(&mut self.group, &self.prompts).map_err(Into::into)?;
        if control.should_stop() {
            return Err(stopped());
        }
        let after = after().map_err(QuantizedRunError::Verification)?;
        let (original_after, derivative_after) = after.inputs();
        let checked_after = guard
            .prepared
            .recheck_observation(&original_after, &derivative_after)
            .map_err(QuantizedRunError::Verification)?;
        if checked_after.checked_at < before.checked_at
            || checked_after.revision_floor < before.revision_floor
            || checked_after.revision < before.revision
            || (checked_after.revision == before.revision && checked_after.digest != before.digest)
        {
            return Err(QuantizedRunError::Verification(
                RegistryError::IntegrityMismatch,
            ));
        }
        if control.should_stop() {
            return Err(stopped());
        }
        guard.completed = true;
        Ok(result)
    }

    pub(crate) fn classify_833<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<crate::classifier::Outcome, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.classify_role(0, email, settings, original, derivative, after, control)
    }

    pub(crate) fn classify_1234<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<crate::classifier::Outcome, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.classify_role(1, email, settings, original, derivative, after, control)
    }

    fn classify_role<F, R>(
        &mut self,
        role: usize,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<crate::classifier::Outcome, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.run_checked(original, derivative, after, control, |group, prompts| {
            let prompt = prompts
                .get(role)
                .and_then(Option::as_ref)
                .ok_or(crate::classifier::ClassifyError::BackendUnavailable)?;
            group.classify_bound(prompt, email, settings, control)
        })
    }

    pub(crate) fn classify_role_strict<F, R>(
        &mut self,
        role: usize,
        email: &crate::email::PreparedEmail,
        settings: crate::classifier::Settings,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<crate::classifier::Outcome, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.run_checked(original, derivative, after, control, |group, prompts| {
            let prompt = prompts
                .get(role)
                .and_then(Option::as_ref)
                .ok_or(crate::classifier::ClassifyError::BackendUnavailable)?;
            group.classify_bound_strict(prompt, email, settings, control)
        })
    }

    fn security_features_strict<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<Vec<f32>, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.run_checked(original, derivative, after, control, |group, _| {
            group.security_features_bound_strict(email, control)
        })
    }

    pub(crate) fn security_features<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<Vec<f32>, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.run_checked(original, derivative, after, control, |group, _| {
            group.security_features_bound(email, control)
        })
    }

    pub(crate) fn security_decisions<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<
        (
            crate::schema::calibration::Decision,
            crate::schema::calibration::Decision,
        ),
        QuantizedRunError,
    >
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.security_decisions_inner(email, original, derivative, after, control, false)
    }

    pub(crate) fn security_decisions_strict<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
    ) -> Result<
        (
            crate::schema::calibration::Decision,
            crate::schema::calibration::Decision,
        ),
        QuantizedRunError,
    >
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        self.security_decisions_inner(email, original, derivative, after, control, true)
    }

    fn security_decisions_inner<F, R>(
        &mut self,
        email: &crate::email::PreparedEmail,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
        strict: bool,
    ) -> Result<
        (
            crate::schema::calibration::Decision,
            crate::schema::calibration::Decision,
        ),
        QuantizedRunError,
    >
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
    {
        let features = if strict {
            self.security_features_strict(email, original, derivative, after, control)?
        } else {
            self.security_features(email, original, derivative, after, control)?
        };
        let mut guard = InvalidateOnFailure {
            prepared: &mut *self.prepared,
            completed: false,
        };
        let security = self.security.as_ref().ok_or(QuantizedRunError::Classifier(
            crate::classifier::ClassifyError::BackendUnavailable,
        ))?;
        let spam = security.spam.score(&features).map_err(|_| {
            QuantizedRunError::Classifier(crate::classifier::ClassifyError::BackendUnavailable)
        })?;
        let phishing = security.phishing.score(&features).map_err(|_| {
            QuantizedRunError::Classifier(crate::classifier::ClassifyError::BackendUnavailable)
        })?;
        if control.should_stop() {
            return Err(QuantizedRunError::Classifier(
                crate::classifier::ClassifyError::Interrupted,
            ));
        }
        #[cfg(all(test, feature = "synthetic-fixtures"))]
        if TEST_PANIC_BEFORE_DECISION.swap(false, std::sync::atomic::Ordering::SeqCst) {
            panic!("synthetic security decision failure");
        }
        let spam = security
            .spam_calibration
            .decide(&security.language, Some(&spam));
        let phishing = security
            .phishing_calibration
            .decide(&security.language, Some(&phishing));
        if control.should_stop() {
            return Err(QuantizedRunError::Classifier(
                crate::classifier::ClassifyError::Interrupted,
            ));
        }
        guard.completed = true;
        Ok((spam, phishing))
    }
}

#[cfg(all(test, feature = "llama-cpp-shared-lora"))]
impl QuantizedNativeSession<'_> {
    pub(crate) fn test_checked<F, G, R>(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        after: F,
        control: &crate::inference::Control,
        operation: G,
    ) -> Result<u8, QuantizedRunError>
    where
        F: FnOnce() -> Result<R, RegistryError>,
        R: UsePair,
        G: FnOnce() -> Result<u8, crate::classifier::ClassifyError>,
    {
        self.run_checked(original, derivative, after, control, |_, _| operation())
    }

    pub(crate) fn test_role_mask(&self) -> Result<[bool; 3], crate::inference::InferenceError> {
        self.group.test_role_mask()
    }
    pub(crate) fn test_features(
        &mut self,
        role: usize,
        input: &str,
        control: &crate::inference::Control,
    ) -> Result<Vec<f32>, crate::inference::InferenceError> {
        self.group.test_features(role, input, control)
    }
    pub(crate) fn test_guard(
        &mut self,
        role: usize,
        input: &str,
        purpose: crate::inference::GuardPurpose,
    ) -> Result<(), crate::inference::InferenceError> {
        self.group.test_guard(role, input, purpose)
    }
}

#[allow(dead_code)]
pub(crate) struct QuantizedChecked<'a> {
    inner: &'a QuantizedInner,
    pid: u32,
}

#[allow(dead_code)]
impl QuantizedChecked<'_> {
    fn check(&self) -> Result<(), RegistryError> {
        if self.pid != std::process::id() {
            Err(RegistryError::Unavailable)
        } else {
            Ok(())
        }
    }
    pub(crate) fn profile(&self) -> Result<SelectedModelProfile, RegistryError> {
        self.check()?;
        Ok(self.inner.profile)
    }
    pub(crate) fn format(&self) -> Result<QuantizedFormat, RegistryError> {
        self.check()?;
        Ok(self.inner.format)
    }
    pub(crate) fn base(&self) -> Result<(ModelDigest, u64), RegistryError> {
        self.check()?;
        Ok((self.inner.derivative.digest, self.inner.derivative.size))
    }
    pub(crate) fn adapter(
        &self,
        index: usize,
    ) -> Result<Option<(ModelDigest, u64)>, RegistryError> {
        self.check()?;
        let snapshot = self
            .inner
            .adapters
            .get(index)
            .ok_or(RegistryError::ValidationRejected)?;
        let id = self.inner.adapter_identities[index];
        Ok(snapshot.as_ref().map(|_| (id.digest, id.size)))
    }
    #[cfg(test)]
    pub(crate) fn test_snapshot(
        &self,
        index: usize,
    ) -> Result<Option<&SealedSnapshot>, RegistryError> {
        self.check()?;
        match index {
            0 => Ok(Some(&self.inner.base)),
            1 | 2 => Ok(self.inner.adapters[index - 1].as_deref()),
            _ => Err(RegistryError::ValidationRejected),
        }
    }
}
