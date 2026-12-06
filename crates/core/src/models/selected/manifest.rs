// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Derive selected artifact identities from an independently identified manifest.
//! Digest matching and HMAC verification are not licensing or inference admission.

use super::*;
use hmac::{Hmac, Mac};
use serde_json::Value;
use std::collections::BTreeMap;

// Protected preparation does not create an admission token.
#[cfg(any(target_os = "linux", windows))]
pub(crate) mod native_preparation;
#[cfg(all(target_os = "linux", target_pointer_width = "64"))]
pub(crate) mod shared;
#[cfg(any(target_os = "linux", windows))]
pub use native_preparation::PreliminaryNativeBundle;

const MAX_MANIFEST_BYTES: usize = 1024 * 1024;
const MAX_FILES: usize = 512;
const SIGNING_DOMAIN: &[u8] = b"fdec-model-candidate/v1\0";
const PATHS: [&str; 9] = [
    "providers/833_step650/classifier-f16.gguf",
    "providers/1234_step960/classifier-f16.gguf",
    "base/base-f16.gguf",
    "runtime-contract.json",
    "runtime-contract.json",
    "security/spam/model.safetensors",
    "security/phishing/model.safetensors",
    "security/spam/calibration.json",
    "security/phishing/calibration.json",
];

#[derive(Deserialize)]
struct Manifest {
    schema: String,
    files: Vec<FileRecord>,
    hmac_sha256: String,
    #[serde(rename = "public_weight_redistribution_approved")]
    _public_weight_redistribution_approved: bool,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct FileRecord {
    path: String,
    sha256: String,
    size: u64,
}

/// A checked identity mapping, not a model-use authorization or HMAC result.
pub struct ManifestSelection {
    identities: SelectedIdentities,
    sizes: [u64; 9],
    manifest_digest: ModelDigest,
    description_digest: ModelDigest,
}

/// A preliminary check bound to one retained immutable candidate.
///
/// This is not an inference admission or a claim that the issuer, status
/// pointer, revision floor, clock or language policy is trusted. It cannot be
/// activated or converted into an admitted bundle. A caller must independently
/// obtain current trust inputs and repeat the check at each required boundary.
pub struct PreliminaryBoundCandidate {
    candidate: SelectedCandidate,
    manifest_digest: ModelDigest,
    description_digest: ModelDigest,
    installation_digest: ModelDigest,
    issuer_public_key: [u8; 32],
    grant_digest: ModelDigest,
}

/// A separate preliminary candidate checked against a v2 language grant.
///
/// This does not issue admission or prove current authority, input language,
/// calibration quality, or atomic revocation fencing. No v1 grant is accepted.
pub struct PreliminaryLanguageBoundCandidate {
    candidate: LanguageCandidate,
    manifest_digest: ModelDigest,
    description_digest: ModelDigest,
    installation_digest: ModelDigest,
    issuer_public_key: [u8; 32],
    grant_digest: ModelDigest,
    #[cfg(any(target_os = "linux", windows))]
    native_preparation_active: std::sync::atomic::AtomicBool,
    #[cfg(any(target_os = "linux", windows))]
    origin_pid: u32,
}

// The original full candidate remains unchanged for existing callers. A
// profiled candidate retains only requested model snapshots; omitted identities
// were verified by streaming at preparation and are not immutable leases.
enum LanguageCandidate {
    Full(SelectedCandidate),
    Profiled(Box<super::profiled::ProfiledSelectedSnapshot>),
}

impl LanguageCandidate {
    fn component(&self, role: Component) -> Option<&Snapshot> {
        match self {
            Self::Full(candidate) => Some(candidate.bundle.component(role)),
            Self::Profiled(candidate) => candidate.component(role),
        }
    }

    fn component_digest(&self, role: Component) -> ModelDigest {
        match self {
            Self::Full(candidate) => candidate.bundle.component(role).digest(),
            Self::Profiled(candidate) => candidate.component_digest(role),
        }
    }

    fn supports(&self, profile: crate::runtime::selected::SelectedModelProfile) -> bool {
        match self {
            Self::Full(_) => true,
            Self::Profiled(candidate) => candidate.supports(profile),
        }
    }

    fn language(&self) -> &str {
        match self {
            Self::Full(candidate) => candidate.bundle.language(),
            Self::Profiled(candidate) => candidate.language(),
        }
    }

    fn prompt_833_canonical(&self) -> ModelDigest {
        match self {
            Self::Full(candidate) => candidate.bundle.prompt_833_canonical(),
            Self::Profiled(candidate) => candidate.prompt_833_canonical(),
        }
    }

    fn prompt_1234_canonical(&self) -> ModelDigest {
        match self {
            Self::Full(candidate) => candidate.bundle.prompt_1234_canonical(),
            Self::Profiled(candidate) => candidate.prompt_1234_canonical(),
        }
    }
}

/// A preliminary v2 verification observation tied to one retained candidate.
///
/// The caller supplied the key, expected status, revision floor, clock and
/// limits; this object does not establish that they are trusted, guarantee
/// freshness, grant legal rights, issue model admission or fence publication.
/// It borrows the candidate so its checked snapshots remain retained. Repeat
/// verification with independently trusted current inputs at every boundary.
/// An observation can become stale immediately after it is created.
///
/// Its private fields cannot be constructed by an external caller:
/// ```compile_fail
/// use fdemailclassifier_core::models::selected::manifest::{PreliminaryLanguageBoundCandidate, PreliminaryVerifiedUse};
/// fn forge(candidate: &PreliminaryLanguageBoundCandidate) -> PreliminaryVerifiedUse<'_> {
///     PreliminaryVerifiedUse { candidate, details: todo!() }
/// }
/// ```
/// Nor can an observation outlive the candidate that retains its snapshots:
/// ```compile_fail
/// use fdemailclassifier_core::models::selected::{manifest::{PreliminaryLanguageBoundCandidate, PreliminaryVerifiedUse}, use_authority::SignedUseInputs};
/// fn escape<'a>(candidate: PreliminaryLanguageBoundCandidate, signed: &SignedUseInputs<'_>) -> PreliminaryVerifiedUse<'a> {
///     candidate.observe_verified_use(signed).unwrap()
/// }
/// ```
/// Internal synthetic native preparation is not a public admission API:
/// ```compile_fail
/// use fdemailclassifier_core::models::selected::manifest::native_preparation;
/// ```
pub struct PreliminaryVerifiedUse<'a> {
    candidate: &'a PreliminaryLanguageBoundCandidate,
    details: use_authority::VerifiedUseDetails,
}

impl PreliminaryVerifiedUse<'_> {
    /// The exact retained candidate; it is still not admitted for inference.
    pub fn candidate(&self) -> &PreliminaryLanguageBoundCandidate {
        self.candidate
    }
    /// Grant ID derived from the verified signed v2 document, not caller input.
    pub fn grant_id(&self) -> ModelDigest {
        self.details.grant_id
    }
    pub fn grant_digest(&self) -> ModelDigest {
        self.details.grant_digest
    }
    pub fn evidence_digest(&self) -> ModelDigest {
        self.details.evidence_digest
    }
    pub fn status_digest(&self) -> ModelDigest {
        self.details.status_digest
    }
    pub fn status_revision(&self) -> u64 {
        self.details.status_revision
    }
    /// Inclusive start and exclusive end of the signed grant, in UTC seconds.
    pub fn grant_window(&self) -> (u64, u64) {
        (self.details.grant_not_before, self.details.grant_not_after)
    }
    /// Inclusive issue and exclusive expiry of the signed status, in UTC seconds.
    pub fn status_window(&self) -> (u64, u64) {
        (
            self.details.status_issued_at,
            self.details.status_expires_at,
        )
    }
    /// Caller-supplied check time, which is not independently trusted.
    pub fn checked_at(&self) -> u64 {
        self.details.checked_at
    }
    pub fn issuer_public_key(&self) -> &[u8; 32] {
        &self.candidate.issuer_public_key
    }
    pub fn installation_digest(&self) -> ModelDigest {
        self.candidate.installation_digest
    }
    pub fn manifest_digest(&self) -> ModelDigest {
        self.candidate.manifest_digest
    }
    pub fn description_digest(&self) -> ModelDigest {
        self.candidate.description_digest
    }
    pub fn language(&self) -> &str {
        self.candidate.language()
    }
}

impl PreliminaryLanguageBoundCandidate {
    /// Recheck the original v2 grant against current caller-supplied status and
    /// the language held by this exact retained candidate. Trust and freshness
    /// of the supplied status and time remain the caller's responsibility.
    pub fn recheck(
        &self,
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        self.observe_verified_use(signed).map(|_| ())
    }

    /// Recheck the retained candidate and return the verified signed fields.
    /// The result is a short-lived observation, not an authorization token.
    pub fn observe_verified_use<'a>(
        &'a self,
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<PreliminaryVerifiedUse<'a>, RegistryError> {
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
            || signed.context.installation_digest != self.installation_digest
            || signed.issuer_public_key != &self.issuer_public_key
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let details = signed.verified_language_details(self.candidate.language())?;
        if details.grant_digest != self.grant_digest {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(PreliminaryVerifiedUse {
            candidate: self,
            details,
        })
    }

    /// Return the exact language group retained by the candidate.
    pub fn language(&self) -> &str {
        self.candidate.language()
    }

    /// Inspect a checked component identity; this does not authorize use.
    /// Omitted model bytes were verified at preparation but are not retained.
    pub fn component_digest(&self, component: Component) -> ModelDigest {
        self.candidate.component_digest(component)
    }

    /// Whether this candidate retains the immutable model bytes for all roles.
    /// This does not authorize model use or prove current status.
    pub fn retains_profile(&self, profile: crate::runtime::selected::SelectedModelProfile) -> bool {
        self.candidate.supports(profile)
    }
}

impl PreliminaryBoundCandidate {
    /// Recheck the same signed grant and issuer against a caller-supplied
    /// current status. This makes no atomic promise about later revocation;
    /// trusted freshness and rollback protection remain the caller's duty.
    pub fn recheck(
        &self,
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
            || signed.context.installation_digest != self.installation_digest
            || signed.issuer_public_key != &self.issuer_public_key
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        // The verifier bounds and validates both documents before hashing them.
        signed.verify()?;
        let grant_digest = ModelDigest(Sha256::digest(signed.grant_bytes).into());
        if grant_digest != self.grant_digest {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(())
    }

    /// Inspect the identity of a component retained by this exact candidate.
    pub fn component_digest(&self, component: Component) -> ModelDigest {
        self.candidate.bundle.component(component).digest()
    }

    /// Language retained by the candidate; it is not authorized by the grant.
    pub fn language(&self) -> &str {
        self.candidate.bundle.language()
    }
}

impl ManifestSelection {
    /// Authenticate a producer-written canonical manifest with a trusted key,
    /// then bind its named files to the selected description. The supported
    /// canonical subset is ASCII JSON with integer numbers only. This check is
    /// neither current-use authority nor inference admission.
    pub fn from_authenticated_manifest(
        manifest_bytes: &[u8],
        key: &[u8; 32],
        description_bytes: &[u8],
        language: &str,
    ) -> Result<Self, RegistryError> {
        authenticate_manifest(manifest_bytes, key)?;
        let expected = ModelDigest(Sha256::digest(manifest_bytes).into());
        Self::from_manifest(manifest_bytes, expected, description_bytes, language)
    }

    /// Validate exact manifest bytes against an independently trusted digest,
    /// then bind its named files to the selected classifier description.
    /// The caller separately verifies the manifest signature and current rights.
    pub fn from_manifest(
        manifest_bytes: &[u8],
        expected_manifest: ModelDigest,
        description_bytes: &[u8],
        language: &str,
    ) -> Result<Self, RegistryError> {
        if manifest_bytes.len() > MAX_MANIFEST_BYTES || description_bytes.len() > 64 * 1024 {
            return Err(RegistryError::ValidationRejected);
        }
        let actual: [u8; 32] = Sha256::digest(manifest_bytes).into();
        if actual != expected_manifest.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        let manifest: Manifest = serde_json::from_slice(manifest_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        if manifest.schema != "fdec-model-candidate/v1"
            || manifest.files.is_empty()
            || manifest.files.len() > MAX_FILES
            || ModelDigest::parse(&manifest.hmac_sha256).is_err()
        {
            return Err(RegistryError::ValidationRejected);
        }

        let mut files = BTreeMap::new();
        for file in &manifest.files {
            let safe = !file.path.is_empty()
                && file.path.len() <= 512
                && !file
                    .path
                    .bytes()
                    .any(|b| b.is_ascii_control() || matches!(b, b'\\' | b':'))
                && file
                    .path
                    .split('/')
                    .all(|part| !part.is_empty() && part != "." && part != "..");
            if !safe
                || file.size == 0
                || ModelDigest::parse(&file.sha256).is_err()
                || files.insert(file.path.as_str(), file).is_some()
            {
                return Err(RegistryError::ValidationRejected);
            }
        }
        let lookup = |name| -> Result<(ModelDigest, u64), RegistryError> {
            let record = files.get(name).ok_or(RegistryError::ValidationRejected)?;
            Ok((
                ModelDigest::parse(&record.sha256)
                    .map_err(|_| RegistryError::ValidationRejected)?,
                record.size,
            ))
        };
        let (description_digest, description_size) = lookup("classifier.json")?;
        if u64::try_from(description_bytes.len()).ok() != Some(description_size) {
            return Err(RegistryError::ValidationRejected);
        }
        let actual_description: [u8; 32] = Sha256::digest(description_bytes).into();
        if actual_description != description_digest.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        let description: FrozenSelection = serde_json::from_slice(description_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        let components: Vec<_> = PATHS.into_iter().map(lookup).collect::<Result<_, _>>()?;
        let sizes: [u64; 9] = components
            .iter()
            .map(|(_, size)| *size)
            .collect::<Vec<_>>()
            .try_into()
            .map_err(|_| RegistryError::ValidationRejected)?;
        let identities = SelectedIdentities {
            provider_833: components[0].0,
            provider_1234: components[1].0,
            base_encoder: components[2].0,
            prompt_833: components[3].0,
            prompt_1234: components[4].0,
            prompt_833_canonical: ModelDigest::parse(
                &description
                    .general_providers
                    .provider_833
                    .inference_contract_sha256,
            )
            .map_err(|_| RegistryError::ValidationRejected)?,
            prompt_1234_canonical: ModelDigest::parse(
                &description
                    .general_providers
                    .provider_1234
                    .inference_contract_sha256,
            )
            .map_err(|_| RegistryError::ValidationRejected)?,
            spam_head: components[5].0,
            phishing_head: components[6].0,
            spam_calibration: components[7].0,
            phishing_calibration: components[8].0,
            language: language.to_owned(),
        };
        if language.is_empty() || language.len() > 64 {
            return Err(RegistryError::ValidationRejected);
        }
        identities.verify_selection(description_bytes, description_digest)?;
        Ok(Self {
            identities,
            sizes,
            manifest_digest: ModelDigest(actual),
            description_digest,
        })
    }

    pub fn identities(&self) -> &SelectedIdentities {
        &self.identities
    }

    /// Perform preliminary use-document checks for these exact manifest and
    /// description bytes, then prepare their verified component snapshots.
    ///
    /// This does not activate or admit a model, prove the caller's key or status
    /// source trustworthy, check evidence rights, or bind authority to the
    /// returned candidate after this call. Other registry preparation and
    /// activation paths remain available. The caller must independently bind
    /// current authority to the actual immutable snapshot and revalidate it
    /// before use and result publication. The selected language is caller input
    /// and is not authenticated by these documents; it needs a separate policy.
    pub fn prepare_with_preliminary_use(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<SelectedCandidate, RegistryError> {
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        signed.verify()?;
        self.prepare(registry, description)
    }

    /// Retain the checked immutable candidate and the exact identities needed
    /// to recheck the same grant against a later independently trusted status.
    /// This does not authenticate the caller's trust inputs or admit a model.
    pub fn prepare_bound_preliminary_use(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<PreliminaryBoundCandidate, RegistryError> {
        let candidate = self.prepare_with_preliminary_use(registry, description, signed)?;
        Ok(PreliminaryBoundCandidate {
            candidate,
            manifest_digest: self.manifest_digest,
            description_digest: self.description_digest,
            installation_digest: signed.context.installation_digest,
            issuer_public_key: *signed.issuer_public_key,
            grant_digest: ModelDigest(Sha256::digest(signed.grant_bytes).into()),
        })
    }

    /// Check a v2 signed language list and bind it to a retained candidate.
    /// This does not authenticate the caller's trust inputs or admit a model.
    pub fn prepare_language_bound_preliminary_use(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        signed: &use_authority::SignedUseInputs<'_>,
    ) -> Result<PreliminaryLanguageBoundCandidate, RegistryError> {
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        signed.verify_language(&self.identities.language)?;
        let candidate = self.prepare(registry, description)?;
        signed.verify_language(candidate.bundle.language())?;
        Ok(PreliminaryLanguageBoundCandidate {
            candidate: LanguageCandidate::Full(candidate),
            manifest_digest: self.manifest_digest,
            description_digest: self.description_digest,
            installation_digest: signed.context.installation_digest,
            issuer_public_key: *signed.issuer_public_key,
            grant_digest: ModelDigest(Sha256::digest(signed.grant_bytes).into()),
            #[cfg(any(target_os = "linux", windows))]
            native_preparation_active: std::sync::atomic::AtomicBool::new(false),
            #[cfg(any(target_os = "linux", windows))]
            origin_pid: std::process::id(),
        })
    }

    /// Prepare a selected subset while stream-verifying every omitted model.
    /// Omitted model bytes are not retained and cannot be staged later. The
    /// complete description, metadata, signed inputs and sizes are still checked.
    /// As with the full path, this is neither admission nor a rights decision.
    pub fn prepare_language_bound_preliminary_use_with_profile(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        signed: &use_authority::SignedUseInputs<'_>,
        profile: crate::runtime::selected::SelectedModelProfile,
    ) -> Result<PreliminaryLanguageBoundCandidate, RegistryError> {
        if profile == crate::runtime::selected::SelectedModelProfile::FULL {
            return self.prepare_language_bound_preliminary_use(registry, description, signed);
        }
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        signed.verify_language(&self.identities.language)?;
        let candidate = registry.prepare_profiled_verified(
            &self.identities,
            description,
            self.description_digest,
            self.sizes,
            profile,
        )?;
        signed.verify_language(candidate.language())?;
        Ok(PreliminaryLanguageBoundCandidate {
            candidate: LanguageCandidate::Profiled(Box::new(candidate)),
            manifest_digest: self.manifest_digest,
            description_digest: self.description_digest,
            installation_digest: signed.context.installation_digest,
            issuer_public_key: *signed.issuer_public_key,
            grant_digest: ModelDigest(Sha256::digest(signed.grant_bytes).into()),
            #[cfg(any(target_os = "linux", windows))]
            native_preparation_active: std::sync::atomic::AtomicBool::new(false),
            #[cfg(any(target_os = "linux", windows))]
            origin_pid: std::process::id(),
        })
    }

    /// Verify and prepare snapshots; mismatched manifest lengths never activate.
    pub fn prepare(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
    ) -> Result<SelectedCandidate, RegistryError> {
        let candidate =
            registry.prepare_verified(&self.identities, description, self.description_digest)?;
        if candidate
            .bundle
            .parts
            .iter()
            .zip(self.sizes)
            .any(|(part, size)| u64::try_from(part.bytes().len()).ok() != Some(size))
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(candidate)
    }
}

fn authenticate_manifest(bytes: &[u8], key: &[u8; 32]) -> Result<(), RegistryError> {
    if bytes.len() > MAX_MANIFEST_BYTES || !bytes.is_ascii() {
        return Err(RegistryError::ValidationRejected);
    }
    let body = bytes.strip_suffix(b"\n").unwrap_or(bytes);
    let mut value: Value =
        serde_json::from_slice(body).map_err(|_| RegistryError::ValidationRejected)?;
    fn integer_numbers(value: &Value) -> bool {
        match value {
            Value::Number(number) => number.is_i64() || number.is_u64(),
            Value::Array(values) => values.iter().all(integer_numbers),
            Value::Object(values) => values.values().all(integer_numbers),
            _ => true,
        }
    }
    if !integer_numbers(&value)
        || serde_json::to_vec(&value).map_err(|_| RegistryError::ValidationRejected)? != body
    {
        return Err(RegistryError::ValidationRejected);
    }
    let object = value
        .as_object_mut()
        .ok_or(RegistryError::ValidationRejected)?;
    if object.len() != 5
        || object.get("schema").and_then(Value::as_str) != Some("fdec-model-candidate/v1")
        || object.get("public_weight_redistribution_approved") != Some(&Value::Bool(false))
        || !object.get("context").is_some_and(Value::is_object)
        || !object.get("files").is_some_and(Value::is_array)
    {
        return Err(RegistryError::ValidationRejected);
    }
    let tag = object
        .remove("hmac_sha256")
        .and_then(|v| v.as_str().map(str::to_owned))
        .and_then(|tag| ModelDigest::parse(&tag).ok())
        .ok_or(RegistryError::ValidationRejected)?;
    let canonical = serde_json::to_vec(&value).map_err(|_| RegistryError::ValidationRejected)?;
    let mut mac =
        Hmac::<Sha256>::new_from_slice(key).map_err(|_| RegistryError::ValidationRejected)?;
    mac.update(SIGNING_DOMAIN);
    mac.update(&canonical);
    mac.verify_slice(&tag.0)
        .map_err(|_| RegistryError::IntegrityMismatch)
}

#[cfg(test)]
mod authentication_tests {
    use super::*;

    // Produced independently with Python's json.dumps and hmac.new, using a
    // synthetic key 00..1f. This is not a project key or production manifest.
    const PRODUCER_VECTOR: &str = r#"{"context":{"kind":"technical-container-fixture","records":42},"files":[],"hmac_sha256":"04ba86c12a73ebaf8b5690f5e23d60cd3c6cb01479e5e1a4dbcd7390afff6a82","public_weight_redistribution_approved":false,"schema":"fdec-model-candidate/v1"}"#;

    #[test]
    fn producer_hmac_vector_and_ambiguous_json_fail_closed() {
        let key = std::array::from_fn(|i| i as u8);
        assert_eq!(
            authenticate_manifest(PRODUCER_VECTOR.as_bytes(), &key),
            Ok(())
        );
        assert_eq!(
            authenticate_manifest(format!("{PRODUCER_VECTOR}\n").as_bytes(), &key),
            Ok(())
        );
        assert_eq!(
            authenticate_manifest(PRODUCER_VECTOR.as_bytes(), &[42; 32]),
            Err(RegistryError::IntegrityMismatch)
        );
        let changed = PRODUCER_VECTOR.replace("records\":42", "records\":43");
        assert_eq!(
            authenticate_manifest(changed.as_bytes(), &key),
            Err(RegistryError::IntegrityMismatch)
        );
        for invalid in [
            PRODUCER_VECTOR.replace("records\":42", "records\":42,\"records\":42"),
            PRODUCER_VECTOR.replace("records\":42", "records\":42.0"),
            PRODUCER_VECTOR.replace("records\":42", "records\": 42"),
            PRODUCER_VECTOR.replace("records\":42", "records\":\"é\""),
            format!("{PRODUCER_VECTOR}\n\n"),
        ] {
            assert_eq!(
                authenticate_manifest(invalid.as_bytes(), &key),
                Err(RegistryError::ValidationRejected)
            );
        }
    }

    #[test]
    #[ignore = "requires original manifest streamed from the authenticated archive"]
    fn original_manifest_accepts_supported_canonical_form_before_rejecting_test_key() {
        let mut bytes = Vec::new();
        std::io::Read::read_to_end(&mut std::io::stdin().lock(), &mut bytes).unwrap();
        assert_eq!(
            format!("{:x}", Sha256::digest(&bytes)),
            "c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689"
        );
        assert_eq!(
            authenticate_manifest(&bytes, &[17; 32]),
            Err(RegistryError::IntegrityMismatch)
        );
    }
}
