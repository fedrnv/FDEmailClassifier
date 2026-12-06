// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Bounded specialist arithmetic. Digest checks do not grant model admission.
//!
//! The caller must independently bind the encoder, feature input, head, target,
//! calibration and language to the same admitted classifier and request. These
//! functions do not establish that authority or authorize processing mail.

use crate::schema::calibration::{Abstention, Decision, MarginBand};
use crate::{
    email::PreparedEmail,
    inference::{Control, InferenceError, Model},
};
use serde::de::{Error as _, MapAccess, Visitor};
use serde::{Deserialize, Deserializer};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fmt;
use std::marker::PhantomData;

const FEATURES: usize = 1024;
const DATA_BYTES: usize = (FEATURES + 1) * 4;
const MAX_HEADER: usize = 1024;
const MAX_CALIBRATION: usize = 64 * 1024;

/// Extract security features with the producer's canonical subject/body JSON.
/// The caller must bind `model` to the independently admitted base encoder.
/// The returned vector can reveal message contents and must not be logged.
pub fn extract_features(
    model: &mut dyn Model,
    email: &PreparedEmail,
    control: &Control,
) -> Result<Vec<f32>, super::ClassifyError> {
    match extract_features_inner(model, email, control, false) {
        Ok(features) => Ok(features),
        Err(super::StrictClassifyError::Other(error)) => Err(error),
        Err(super::StrictClassifyError::NativeContextLimit) => {
            Err(super::ClassifyError::BackendUnavailable)
        }
    }
}

/// Diagnostic only: this does not authorize retries or establish current status.
#[allow(dead_code)]
pub(crate) fn extract_features_strict(
    model: &mut dyn Model,
    email: &PreparedEmail,
    control: &Control,
) -> Result<Vec<f32>, super::StrictClassifyError> {
    let result = extract_features_inner(model, email, control, true);
    if control.should_stop() {
        return Err(super::ClassifyError::Interrupted.into());
    }
    result
}

fn extract_features_inner(
    model: &mut dyn Model,
    email: &PreparedEmail,
    control: &Control,
    strict: bool,
) -> Result<Vec<f32>, super::StrictClassifyError> {
    use super::{ClassifyError, MAX_BYTES, StrictClassifyError};
    if control.should_stop() {
        return Err(ClassifyError::Interrupted.into());
    }
    if email.subject_truncated() || email.body_truncated() {
        return Err(ClassifyError::InputTruncated.into());
    }
    if email.subject().len().saturating_add(email.body().len()) > MAX_BYTES {
        return Err(ClassifyError::InputTooLong.into());
    }
    let subject = serde_json::to_string(email.subject()).expect("string serialization");
    let body = serde_json::to_string(email.body()).expect("string serialization");
    let input = format!("{{\"body\":{body},\"subject\":{subject}}}");
    if input.len() > MAX_BYTES {
        return Err(ClassifyError::InputTooLong.into());
    }
    let checked = model.validate_untrusted_span(
        &input,
        0..input.len(),
        crate::inference::GuardPurpose::SelectedSecurity,
        Some(control),
    );
    if strict && control.should_stop() {
        return Err(ClassifyError::Interrupted.into());
    }
    if strict && matches!(checked, Err(InferenceError::ContextLimit)) {
        return Err(StrictClassifyError::NativeContextLimit);
    }
    checked.map_err(super::guard_error)?;
    let features = model.security_features(&input, control);
    if strict && control.should_stop() {
        return Err(ClassifyError::Interrupted.into());
    }
    if strict && matches!(features, Err(InferenceError::ContextLimit)) {
        return Err(StrictClassifyError::NativeContextLimit);
    }
    let features = features.map_err(|error| match error {
        InferenceError::Cancelled => ClassifyError::Interrupted,
        InferenceError::ContextLimit | InferenceError::InvalidInput => ClassifyError::InputTooLong,
        _ => ClassifyError::BackendUnavailable,
    })?;
    if control.should_stop() {
        return Err(ClassifyError::Interrupted.into());
    }
    if features.len() != FEATURES || features.iter().any(|value| !value.is_finite()) {
        return Err(ClassifyError::BackendUnavailable.into());
    }
    Ok(features)
}

/// A static error that never contains model, message or path contents.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SecurityError {
    InvalidArtifact,
    InvalidFeatures,
}

impl fmt::Display for SecurityError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidArtifact => "invalid security artifact",
            Self::InvalidFeatures => "invalid security features",
        })
    }
}
impl std::error::Error for SecurityError {}

/// The two independently trained binary specialists in the selected bundle.
#[derive(Clone, Copy)]
pub enum Specialist {
    Spam,
    Phishing,
}
impl Specialist {
    fn key(self) -> &'static str {
        match self {
            Self::Spam => "security:spam",
            Self::Phishing => "security:phishing",
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Tensor {
    dtype: String,
    shape: Vec<usize>,
    data_offsets: [usize; 2],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct HeadHeader {
    #[serde(default, rename = "__metadata__")]
    _metadata: Option<()>,
    bias: Tensor,
    weight: Tensor,
}

/// Private tensor values are never serialized or included in debug output.
pub struct SecurityHead {
    digest: String,
    weights: Vec<f32>,
    bias: f32,
}

/// A score is bound to the exact head that produced it and is not printable.
pub struct SecurityScore {
    head_digest: String,
    value: f32,
}

fn digest_matches(bytes: &[u8], expected: &str) -> bool {
    super::is_hash(expected) && format!("{:x}", Sha256::digest(bytes)) == expected
}

impl SecurityHead {
    /// Accept the selected F32 `[1, 1024]` linear-head safetensors layout.
    /// `expected_sha256` must be sourced from an independently trusted bundle.
    /// A matching digest does not establish licensing, consent or model identity.
    pub fn from_safetensors(bytes: &[u8], expected_sha256: &str) -> Result<Self, SecurityError> {
        let invalid = || SecurityError::InvalidArtifact;
        if bytes.len() < 8 + DATA_BYTES || bytes.len() > 8 + MAX_HEADER + DATA_BYTES {
            return Err(invalid());
        }
        if !digest_matches(bytes, expected_sha256) {
            return Err(invalid());
        }
        let header_len = u64::from_le_bytes(bytes[..8].try_into().map_err(|_| invalid())?);
        let header_len = usize::try_from(header_len).map_err(|_| invalid())?;
        if header_len == 0 || header_len > MAX_HEADER || bytes.len() != 8 + header_len + DATA_BYTES
        {
            return Err(invalid());
        }
        let header: HeadHeader =
            serde_json::from_slice(&bytes[8..8 + header_len]).map_err(|_| invalid())?;
        if header.bias.dtype != "F32"
            || header.bias.shape != [1]
            || header.bias.data_offsets != [0, 4]
            || header.weight.dtype != "F32"
            || header.weight.shape != [1, FEATURES]
            || header.weight.data_offsets != [4, DATA_BYTES]
        {
            return Err(invalid());
        }
        let mut values = bytes[8 + header_len..]
            .as_chunks::<4>()
            .0
            .iter()
            .map(|chunk| f32::from_le_bytes(*chunk));
        let bias = values.next().ok_or_else(invalid)?;
        let weights: Vec<f32> = values.collect();
        if !bias.is_finite() || weights.len() != FEATURES || weights.iter().any(|v| !v.is_finite())
        {
            return Err(invalid());
        }
        Ok(Self {
            digest: expected_sha256.to_owned(),
            weights,
            bias,
        })
    }

    /// Compute an uncalibrated float32 logit margin. The features are private.
    /// Different kernels can round differently near a decision boundary; this
    /// implementation has not qualified actual-model numerical tolerances.
    pub fn score(&self, features: &[f32]) -> Result<SecurityScore, SecurityError> {
        if features.len() != FEATURES || features.iter().any(|v| !v.is_finite()) {
            return Err(SecurityError::InvalidFeatures);
        }
        let dot = self
            .weights
            .iter()
            .zip(features)
            .fold(0.0_f32, |sum, (w, x)| sum + w * x);
        let score = dot + self.bias;
        if !score.is_finite() {
            return Err(SecurityError::InvalidFeatures);
        }
        Ok(SecurityScore {
            head_digest: self.digest.clone(),
            value: score,
        })
    }
}

// Serde's standard map accepts duplicate keys; those can make different
// consumers select different security policies from the same signed file.
struct UniqueMap<T>(BTreeMap<String, T>);
impl<'de, T: Deserialize<'de>> Deserialize<'de> for UniqueMap<T> {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        struct MapVisitor<T>(PhantomData<T>);
        impl<'de, T: Deserialize<'de>> Visitor<'de> for MapVisitor<T> {
            type Value = UniqueMap<T>;
            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("a map without duplicate keys")
            }
            fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<Self::Value, A::Error> {
                let mut values = BTreeMap::new();
                while let Some((key, value)) = map.next_entry::<String, T>()? {
                    if values.insert(key, value).is_some() {
                        return Err(A::Error::custom("duplicate key"));
                    }
                }
                Ok(UniqueMap(values))
            }
        }
        deserializer.deserialize_map(MapVisitor(PhantomData))
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ModelIdentity {
    id: String,
    revision: String,
    sha256: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CalibrationDocument {
    schema: String,
    score_kind: String,
    probabilities_estimated: bool,
    fit_role: String,
    model: ModelIdentity,
    min_class_support: u64,
    min_tail_support: u64,
    policies: UniqueMap<UniqueMap<Policy>>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Policy {
    status: String,
    reason: String,
    minimum: Option<f64>,
    maximum: Option<f64>,
    negative_cut: Option<f64>,
    positive_cut: Option<f64>,
    threshold: Option<f64>,
    negative_support: u64,
    positive_support: u64,
    unmeasured_validation_rows: u64,
}

/// A target-specific validation band; it is not an admission or probability.
pub struct SecurityCalibration {
    head_digest: String,
    language: String,
    band: Option<MarginBand>,
}
impl SecurityCalibration {
    /// Validate the exact artifact digest and bind its model hash to the head.
    /// Only the explicitly supplied group is used: `und` is not a wildcard.
    /// Support counts establish necessary bounds, not actual empirical tail
    /// counts; those require independent validation of the producer evidence.
    pub fn from_json(
        bytes: &[u8],
        expected_sha256: &str,
        head: &SecurityHead,
        target: Specialist,
        language: &str,
    ) -> Result<Self, SecurityError> {
        let invalid = || SecurityError::InvalidArtifact;
        if bytes.len() > MAX_CALIBRATION || !digest_matches(bytes, expected_sha256) {
            return Err(invalid());
        }
        let doc: CalibrationDocument = serde_json::from_slice(bytes).map_err(|_| invalid())?;
        if doc.schema != "fdec-margin-calibration/v1"
            || doc.score_kind != "binary-logit-margin/v1"
            || doc.fit_role != "validation-only"
            || doc.probabilities_estimated
            || doc.model.id.is_empty()
            || doc.model.revision.is_empty()
            || doc.model.sha256 != head.digest
            || !(2..=100_000).contains(&doc.min_class_support)
            || !(2..=100_000).contains(&doc.min_tail_support)
            || language.is_empty()
            || language.len() > 64
        {
            return Err(invalid());
        }
        let policy = doc
            .policies
            .0
            .get(language)
            .and_then(|group| group.0.get(target.key()));
        let band = match policy {
            None => None,
            Some(p) if p.status == "unsupported" => None,
            Some(p) if p.status == "supported" => {
                if p.reason != "empirical_tails"
                    || p.negative_support < doc.min_class_support
                    || p.positive_support < doc.min_class_support
                    || p.negative_cut.is_some() && p.negative_support < doc.min_tail_support
                    || p.positive_cut.is_some() && p.positive_support < doc.min_tail_support
                    || p.negative_support
                        .checked_add(p.positive_support)
                        .and_then(|v| v.checked_add(p.unmeasured_validation_rows))
                        .is_none_or(|v| v > 100_000)
                {
                    return Err(invalid());
                }
                let (Some(min), Some(max)) = (p.minimum, p.maximum) else {
                    return Err(invalid());
                };
                if p.threshold
                    .is_none_or(|v| !v.is_finite() || v < min || v > max)
                {
                    return Err(invalid());
                }
                Some(
                    MarginBand::new(min, max, p.negative_cut, p.positive_cut)
                        .map_err(|_| invalid())?,
                )
            }
            Some(_) => return Err(invalid()),
        };
        Ok(Self {
            head_digest: head.digest.clone(),
            language: language.to_owned(),
            band,
        })
    }

    /// Abstain for another head or language, and for unsupported/unmeasured scores.
    pub fn decide(&self, language: &str, score: Option<&SecurityScore>) -> Decision {
        if self.language != language || score.is_some_and(|s| self.head_digest != s.head_digest) {
            return Decision::Abstained(Abstention::Unsupported);
        }
        crate::schema::calibration::decide(self.band.as_ref(), score.map(|s| f64::from(s.value)))
    }
}

#[cfg(test)]
mod tests;
