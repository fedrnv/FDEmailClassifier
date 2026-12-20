//! Candidate offline signature checks for a private-use decision and its status.
//!
//! An optional preliminary candidate-preparation path uses these checks, but
//! they do not issue runtime admission or establish trusted authority.
//! A caller must obtain the issuer key, current status digest, minimum revision,
//! time and limits from independently trusted administration, not from a model
//! package or ordinary request. It must also review the evidence and enforce the
//! current status again before publishing any result. Signatures cannot establish
//! legal rights, reliable clocks, freshness of an attacker-controlled pointer or
//! quality. No signing key or issuer is configured here.

use super::{ModelDigest, RegistryError};
use ed25519_dalek::{Signature, VerifyingKey};
use serde::Deserialize;
use serde::de::DeserializeOwned;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

const GRANT_DOMAIN: &[u8] = b"fdec-private-use-grant/v1\0";
const LANGUAGE_GRANT_DOMAIN: &[u8] = b"fdec-private-use-grant/v2\0";
const STATUS_DOMAIN: &[u8] = b"fdec-private-use-status/v1\0";
const MAX_GRANT_BYTES: usize = 4096;
const MAX_STATUS_BYTES: usize = 96 * 1024;
const MAX_REVOKED_GRANTS: usize = 1024;
const MAX_LANGUAGES: usize = 32;
const FULL_PURPOSE: &str = "fdfiles-private-classification/v1";
const TOPICS_PURPOSE: &str = "fdfiles-private-topic-classification/v1";

/// Independently supplied expectations. None are discovered from the package.
/// `status_digest` must identify the current status from trusted storage, and
/// `minimum_status_revision` must be protected against rollback by the caller.
#[derive(Clone, Copy)]
pub struct UseContext {
    pub manifest_digest: ModelDigest,
    pub description_digest: ModelDigest,
    pub installation_digest: ModelDigest,
    pub status_digest: ModelDigest,
    pub minimum_status_revision: u64,
    pub now_utc_seconds: u64,
    pub maximum_status_age_seconds: u64,
    pub maximum_grant_lifetime_seconds: u64,
}

/// Candidate documents and independently configured verification inputs.
/// Possession of this value is not proof that its key or context is trusted.
pub struct SignedUseInputs<'a> {
    pub issuer_public_key: &'a [u8; 32],
    pub grant_bytes: &'a [u8],
    pub grant_signature: &'a [u8; 64],
    pub status_bytes: &'a [u8],
    pub status_signature: &'a [u8; 64],
    pub context: &'a UseContext,
}

/// A bounded owned observation for an internal host source. Its contents are
/// not trusted merely because they are owned, and must never be logged.
pub(crate) struct OwnedSignedUse {
    issuer_public_key: [u8; 32],
    grant_bytes: Box<[u8]>,
    grant_signature: [u8; 64],
    status_bytes: Box<[u8]>,
    status_signature: [u8; 64],
    context: UseContext,
}

#[allow(dead_code)] // Constructed by a future trusted internal host source.
impl OwnedSignedUse {
    /// Validate borrowed document sizes before allocating any owned copy.
    pub(crate) fn check_borrowed(input: &SignedUseInputs<'_>) -> Result<(), RegistryError> {
        if input.grant_bytes.len() > MAX_GRANT_BYTES || input.status_bytes.len() > MAX_STATUS_BYTES
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(())
    }

    pub(crate) fn from_borrowed(input: &SignedUseInputs<'_>) -> Result<Self, RegistryError> {
        Self::check_borrowed(input)?;
        Self::new(
            *input.issuer_public_key,
            input.grant_bytes.to_vec(),
            *input.grant_signature,
            input.status_bytes.to_vec(),
            *input.status_signature,
            *input.context,
        )
    }

    pub(crate) fn new(
        issuer_public_key: [u8; 32],
        grant_bytes: Vec<u8>,
        grant_signature: [u8; 64],
        status_bytes: Vec<u8>,
        status_signature: [u8; 64],
        context: UseContext,
    ) -> Result<Self, RegistryError> {
        if grant_bytes.len() > MAX_GRANT_BYTES
            || grant_bytes.capacity() > MAX_GRANT_BYTES
            || status_bytes.len() > MAX_STATUS_BYTES
            || status_bytes.capacity() > MAX_STATUS_BYTES
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(Self {
            issuer_public_key,
            grant_bytes: grant_bytes.into_boxed_slice(),
            grant_signature,
            status_bytes: status_bytes.into_boxed_slice(),
            status_signature,
            context,
        })
    }

    pub(crate) fn inputs(&self) -> SignedUseInputs<'_> {
        SignedUseInputs {
            issuer_public_key: &self.issuer_public_key,
            grant_bytes: &self.grant_bytes,
            grant_signature: &self.grant_signature,
            status_bytes: &self.status_bytes,
            status_signature: &self.status_signature,
            context: &self.context,
        }
    }
}

impl SignedUseInputs<'_> {
    pub(crate) fn verify(&self) -> Result<(), RegistryError> {
        verify_private_use(
            self.issuer_public_key,
            self.grant_bytes,
            self.grant_signature,
            self.status_bytes,
            self.status_signature,
            self.context,
        )
    }

    pub(crate) fn verify_language(&self, language: &str) -> Result<(), RegistryError> {
        verify_private_use_inner(
            self.issuer_public_key,
            self.grant_bytes,
            self.grant_signature,
            self.status_bytes,
            self.status_signature,
            self.context,
            Some(language),
        )
    }

    pub(super) fn verified_language_details(
        &self,
        language: &str,
    ) -> Result<VerifiedUseDetails, RegistryError> {
        verify_private_use_details(self, Some(language), FULL_PURPOSE)
    }

    pub(super) fn verified_topics_details(
        &self,
        language: &str,
    ) -> Result<VerifiedUseDetails, RegistryError> {
        verify_private_use_details(self, Some(language), TOPICS_PURPOSE)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Grant {
    schema: String,
    grant_id: String,
    manifest_sha256: String,
    description_sha256: String,
    installation_sha256: String,
    purpose: String,
    evidence_sha256: String,
    not_before: u64,
    not_after: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Status {
    schema: String,
    installation_sha256: String,
    revision: u64,
    issued_at: u64,
    expires_at: u64,
    revoked_grants: Vec<String>,
}

// Derived solely from the same strict verification pass as the use decision.
pub(super) struct VerifiedUseDetails {
    pub(super) grant_id: ModelDigest,
    pub(super) grant_digest: ModelDigest,
    pub(super) evidence_digest: ModelDigest,
    pub(super) status_digest: ModelDigest,
    pub(super) status_revision: u64,
    pub(super) grant_not_before: u64,
    pub(super) grant_not_after: u64,
    pub(super) status_issued_at: u64,
    pub(super) status_expires_at: u64,
    pub(super) checked_at: u64,
}

/// Authenticated status bytes for one externally configured issuer and installation.
/// Authentication does not establish that the status is current or permits use.
pub struct AuthenticatedStatus {
    issuer: [u8; 32],
    installation: ModelDigest,
    digest: ModelDigest,
    revision: u64,
    issued_at: u64,
    expires_at: u64,
    revoked_grants: Vec<ModelDigest>,
}

impl AuthenticatedStatus {
    pub fn revision(&self) -> u64 {
        self.revision
    }

    pub fn digest(&self) -> ModelDigest {
        self.digest
    }

    /// A signed revocation is observable even when this status is not current.
    pub fn revokes(&self, grant_id: ModelDigest) -> bool {
        self.revoked_grants.contains(&grant_id)
    }

    fn check_current(&self, context: &UseContext) -> Result<(), RegistryError> {
        if self.digest != context.status_digest {
            return Err(RegistryError::IntegrityMismatch);
        }
        if self.installation != context.installation_digest
            || context.minimum_status_revision == 0
            || self.revision < context.minimum_status_revision
            || context.maximum_status_age_seconds == 0
            || self.issued_at > context.now_utc_seconds
            || context.now_utc_seconds >= self.expires_at
            || self.expires_at - self.issued_at > context.maximum_status_age_seconds
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(())
    }
}

/// Observe authenticated revisions in one process. This is not a trusted
/// current pointer, durable rollback protection, or an authorization token.
/// Callers must control which signed statuses are supplied; an issuer-signed
/// future or expired higher revision displaces the prior observation.
pub struct StatusObserver {
    issuer: [u8; 32],
    installation: ModelDigest,
    latest: Option<AuthenticatedStatus>,
    conflicted: bool,
}

impl StatusObserver {
    pub fn new(issuer: [u8; 32], installation: ModelDigest) -> Result<Self, RegistryError> {
        checked_key(&issuer)?;
        Ok(Self {
            issuer,
            installation,
            latest: None,
            conflicted: false,
        })
    }

    /// Reject rollback and retain same-revision conflicts until a newer status.
    pub fn observe(&mut self, status: AuthenticatedStatus) -> Result<(), RegistryError> {
        if status.issuer != self.issuer || status.installation != self.installation {
            return Err(RegistryError::ValidationRejected);
        }
        if let Some(latest) = &self.latest {
            if status.revision < latest.revision {
                return Err(RegistryError::ValidationRejected);
            }
            if status.revision == latest.revision {
                if status.digest != latest.digest {
                    self.conflicted = true;
                }
                return if self.conflicted {
                    Err(RegistryError::ValidationRejected)
                } else {
                    Ok(())
                };
            }
        }
        self.latest = Some(status);
        self.conflicted = false;
        Ok(())
    }

    /// A returned observation may already be stale; independently recheck the
    /// trusted current digest, revision floor and time at each use boundary.
    pub fn latest(&self) -> Option<&AuthenticatedStatus> {
        if self.conflicted {
            None
        } else {
            self.latest.as_ref()
        }
    }
}

fn canonical<T: DeserializeOwned>(bytes: &[u8], maximum: usize) -> Result<T, RegistryError> {
    if bytes.is_empty() || bytes.len() > maximum || !bytes.is_ascii() {
        return Err(RegistryError::ValidationRejected);
    }
    // A sorted top-level map produces exactly one encoding and exposes duplicate
    // keys as a mismatch. The typed documents permit only scalars and arrays.
    let value: BTreeMap<String, Value> =
        serde_json::from_slice(bytes).map_err(|_| RegistryError::ValidationRejected)?;
    if serde_json::to_vec(&value).map_err(|_| RegistryError::ValidationRejected)? != bytes {
        return Err(RegistryError::ValidationRejected);
    }
    serde_json::from_slice(bytes).map_err(|_| RegistryError::ValidationRejected)
}

fn verify_signature(
    key: &VerifyingKey,
    domain: &[u8],
    bytes: &[u8],
    signature: &[u8; 64],
) -> Result<(), RegistryError> {
    let mut message = Vec::with_capacity(domain.len() + bytes.len());
    message.extend_from_slice(domain);
    message.extend_from_slice(bytes);
    key.verify_strict(&message, &Signature::from_bytes(signature))
        .map_err(|_| RegistryError::IntegrityMismatch)
}

fn checked_key(issuer_public_key: &[u8; 32]) -> Result<VerifyingKey, RegistryError> {
    let key = VerifyingKey::from_bytes(issuer_public_key)
        .map_err(|_| RegistryError::ValidationRejected)?;
    if key.is_weak() {
        return Err(RegistryError::ValidationRejected);
    }
    Ok(key)
}

/// Authenticate a bounded status without deciding whether it is current or
/// authorizes any grant. The issuer and installation must come from trusted
/// administration, not the status document or a model package.
pub fn authenticate_status(
    issuer_public_key: &[u8; 32],
    installation: ModelDigest,
    bytes: &[u8],
    signature: &[u8; 64],
) -> Result<AuthenticatedStatus, RegistryError> {
    let status: Status = canonical(bytes, MAX_STATUS_BYTES)?;
    let key = checked_key(issuer_public_key)?;
    verify_signature(&key, STATUS_DOMAIN, bytes, signature)?;
    if status.schema != "fdec-private-use-status/v1"
        || ModelDigest::parse(&status.installation_sha256).ok() != Some(installation)
        || status.revision == 0
        || status.issued_at >= status.expires_at
        || status.revoked_grants.len() > MAX_REVOKED_GRANTS
    {
        return Err(RegistryError::ValidationRejected);
    }
    let mut previous: Option<&str> = None;
    let mut revoked_grants = Vec::with_capacity(status.revoked_grants.len());
    for revoked in &status.revoked_grants {
        let id = ModelDigest::parse(revoked).map_err(|_| RegistryError::ValidationRejected)?;
        if previous.is_some_and(|p| p >= revoked.as_str()) {
            return Err(RegistryError::ValidationRejected);
        }
        previous = Some(revoked);
        revoked_grants.push(id);
    }
    Ok(AuthenticatedStatus {
        issuer: *issuer_public_key,
        installation,
        digest: ModelDigest(Sha256::digest(bytes).into()),
        revision: status.revision,
        issued_at: status.issued_at,
        expires_at: status.expires_at,
        revoked_grants,
    })
}

/// Check a candidate signed decision and signed revocation status against
/// separately trusted inputs. Success is **not** an admitted model or a grant
/// of rights. This function has no side effects and is not an issuer.
pub fn verify_private_use(
    issuer_public_key: &[u8; 32],
    grant_bytes: &[u8],
    grant_signature: &[u8; 64],
    status_bytes: &[u8],
    status_signature: &[u8; 64],
    context: &UseContext,
) -> Result<(), RegistryError> {
    verify_private_use_inner(
        issuer_public_key,
        grant_bytes,
        grant_signature,
        status_bytes,
        status_signature,
        context,
        None,
    )
}

fn valid_language(value: &str) -> bool {
    let bytes = value.as_bytes();
    !bytes.is_empty()
        && bytes.len() <= 64
        && bytes[0].is_ascii_alphanumeric()
        && bytes[bytes.len() - 1].is_ascii_alphanumeric()
        && bytes
            .iter()
            .all(|b| b.is_ascii_alphanumeric() || *b == b'-')
        && !bytes.windows(2).any(|pair| pair == b"--")
}

fn verify_private_use_inner(
    issuer_public_key: &[u8; 32],
    grant_bytes: &[u8],
    grant_signature: &[u8; 64],
    status_bytes: &[u8],
    status_signature: &[u8; 64],
    context: &UseContext,
    language: Option<&str>,
) -> Result<(), RegistryError> {
    let signed = SignedUseInputs {
        issuer_public_key,
        grant_bytes,
        grant_signature,
        status_bytes,
        status_signature,
        context,
    };
    verify_private_use_details(&signed, language, FULL_PURPOSE).map(|_| ())
}

fn verify_private_use_details(
    signed: &SignedUseInputs<'_>,
    language: Option<&str>,
    expected_purpose: &str,
) -> Result<VerifiedUseDetails, RegistryError> {
    let SignedUseInputs {
        issuer_public_key,
        grant_bytes,
        grant_signature,
        status_bytes,
        status_signature,
        context,
    } = *signed;
    let grant: Grant = if let Some(selected_language) = language {
        let mut fields: BTreeMap<String, Value> = canonical(grant_bytes, MAX_GRANT_BYTES)?;
        let languages: Vec<String> = serde_json::from_value(
            fields
                .remove("languages")
                .ok_or(RegistryError::ValidationRejected)?,
        )
        .map_err(|_| RegistryError::ValidationRejected)?;
        if !valid_language(selected_language)
            || languages.is_empty()
            || languages.len() > MAX_LANGUAGES
            || languages.iter().any(|entry| !valid_language(entry))
            || languages.windows(2).any(|pair| pair[0] >= pair[1])
            || !languages.iter().any(|entry| entry == selected_language)
        {
            return Err(RegistryError::ValidationRejected);
        }
        serde_json::from_value(Value::Object(fields.into_iter().collect()))
            .map_err(|_| RegistryError::ValidationRejected)?
    } else {
        canonical(grant_bytes, MAX_GRANT_BYTES)?
    };
    let key = checked_key(issuer_public_key)?;
    let (schema, domain) = if language.is_some() {
        ("fdec-private-use-grant/v2", LANGUAGE_GRANT_DOMAIN)
    } else {
        ("fdec-private-use-grant/v1", GRANT_DOMAIN)
    };
    verify_signature(&key, domain, grant_bytes, grant_signature)?;
    let status = authenticate_status(
        issuer_public_key,
        context.installation_digest,
        status_bytes,
        status_signature,
    )?;
    status.check_current(context)?;

    let digest =
        |text: &str| ModelDigest::parse(text).map_err(|_| RegistryError::ValidationRejected);
    let grant_id = digest(&grant.grant_id)?;
    let evidence_digest = digest(&grant.evidence_sha256)?;
    if grant.schema != schema
        || grant.purpose != expected_purpose
        || digest(&grant.manifest_sha256)? != context.manifest_digest
        || digest(&grant.description_sha256)? != context.description_digest
        || digest(&grant.installation_sha256)? != context.installation_digest
        || context.maximum_grant_lifetime_seconds == 0
        || grant.not_before > context.now_utc_seconds
        || context.now_utc_seconds >= grant.not_after
        || grant
            .not_after
            .checked_sub(grant.not_before)
            .is_none_or(|duration| {
                duration == 0 || duration > context.maximum_grant_lifetime_seconds
            })
        || status.revokes(grant_id)
    {
        return Err(RegistryError::ValidationRejected);
    }
    Ok(VerifiedUseDetails {
        grant_id,
        grant_digest: ModelDigest(Sha256::digest(grant_bytes).into()),
        evidence_digest,
        status_digest: status.digest,
        status_revision: status.revision,
        grant_not_before: grant.not_before,
        grant_not_after: grant.not_after,
        status_issued_at: status.issued_at,
        status_expires_at: status.expires_at,
        checked_at: context.now_utc_seconds,
    })
}

#[cfg(test)]
mod tests;
