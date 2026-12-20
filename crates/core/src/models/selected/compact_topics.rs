// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Immutable, signed sparse topic weights. No model or mailbox I/O at inference.

use super::{ModelDigest, RegistryError, topics::TopicsUseBinding, use_authority::SignedUseInputs};
use crate::{email::PreparedEmail, inference::Control, schema::Topic};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};

const SCHEMA: &str = "fdec-compact-topics/v1";
const DESCRIPTION: &[u8] = b"fdec-compact-topics/v1:unicode-alphanumeric-lowercase:binary-word-per-field:subject-x2:single-topic-or-abstain";
pub const MAX_COMPACT_TOPICS_BYTES: usize = 2 * 1024 * 1024;
const MAX_FEATURES: usize = 16_384;
const MAX_TOKEN_BYTES: usize = 48;
const MAX_WEIGHT: i16 = 4096;
const TOPICS: [Topic; 12] = [
    Topic::Work,
    Topic::Personal,
    Topic::Finance,
    Topic::Shopping,
    Topic::Travel,
    Topic::Social,
    Topic::Newsletters,
    Topic::Marketing,
    Topic::Education,
    Topic::Health,
    Topic::Legal,
    Topic::Other,
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Artifact {
    schema: String,
    labels: [Topic; TOPICS.len()],
    minimum_score: i32,
    minimum_margin: i32,
    features: Vec<(String, [i16; TOPICS.len()])>,
}

/// Model admitted against a host-supplied signed use grant and status.
/// The host must independently establish trust in the issuer and exact scope.
pub struct CompactTopicsCandidate {
    weights: HashMap<String, [i16; TOPICS.len()]>,
    minimum_score: i32,
    minimum_margin: i32,
    authority: TopicsUseBinding,
}

impl CompactTopicsCandidate {
    /// The grant's manifest digest is the digest of the complete artifact.
    /// Its description digest identifies this version's exact feature contract.
    /// A v2 topic-use grant must include the scope language `und`.
    pub fn prepare(bytes: &[u8], signed: &SignedUseInputs<'_>) -> Result<Self, RegistryError> {
        if bytes.len() > MAX_COMPACT_TOPICS_BYTES {
            return Err(RegistryError::TooLarge);
        }
        let authority = TopicsUseBinding::verify(
            "und".to_owned(),
            ModelDigest(Sha256::digest(bytes).into()),
            ModelDigest(Sha256::digest(DESCRIPTION).into()),
            signed,
        )?;
        let artifact: Artifact =
            serde_json::from_slice(bytes).map_err(|_| RegistryError::ValidationRejected)?;
        if artifact.schema != SCHEMA
            || artifact.labels != TOPICS
            || !(1..=16_384).contains(&artifact.minimum_score)
            || !(1..=16_384).contains(&artifact.minimum_margin)
            || !(1..=MAX_FEATURES).contains(&artifact.features.len())
        {
            return Err(RegistryError::ValidationRejected);
        }
        let mut weights = HashMap::with_capacity(artifact.features.len());
        let mut represented = [false; TOPICS.len()];
        for (token, values) in artifact.features {
            if token.is_empty()
                || token.len() > MAX_TOKEN_BYTES
                || !token.chars().all(char::is_alphanumeric)
                || token.to_lowercase() != token
                || values.iter().all(|weight| *weight == 0)
                || values
                    .iter()
                    .any(|weight| !(0..=MAX_WEIGHT).contains(weight))
                || weights.insert(token, values).is_some()
            {
                return Err(RegistryError::ValidationRejected);
            }
            for (available, weight) in represented.iter_mut().zip(values) {
                *available |= weight != 0;
            }
        }
        if !represented.into_iter().all(|available| available) {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(Self {
            weights,
            minimum_score: artifact.minimum_score,
            minimum_margin: artifact.minimum_margin,
            authority,
        })
    }

    pub(crate) fn recheck(&self, signed: &SignedUseInputs<'_>) -> Result<(), RegistryError> {
        self.authority.recheck(signed)
    }

    pub(crate) fn classify(&self, email: &PreparedEmail, control: &Control) -> Option<Topic> {
        let mut scores = [0; TOPICS.len()];
        for (text, factor) in [(email.subject(), 2), (email.body(), 1)] {
            let mut seen = HashSet::new();
            for (index, token) in text.split(|c: char| !c.is_alphanumeric()).enumerate() {
                if index % 256 == 0 && control.should_stop() {
                    return None;
                }
                if token.is_empty() || token.len() > MAX_TOKEN_BYTES {
                    continue;
                }
                if let Some((word, weights)) = self.weights.get_key_value(&token.to_lowercase())
                    && seen.insert(word)
                {
                    for (score, weight) in scores.iter_mut().zip(weights) {
                        *score += factor * i32::from(*weight);
                    }
                }
            }
        }
        let mut ranked = std::array::from_fn::<_, { TOPICS.len() }, _>(|index| index);
        ranked.sort_unstable_by_key(|index| std::cmp::Reverse(scores[*index]));
        let first = scores[ranked[0]];
        let second = scores[ranked[1]];
        (first >= self.minimum_score && first - second >= self.minimum_margin)
            .then_some(TOPICS[ranked[0]])
    }
}
