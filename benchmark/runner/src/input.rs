// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_benchmark_spec::{Digest, Purpose};
use fdemailclassifier_core::schema::{
    Classification, Priority, SchemaVersion, Security, Status, SuggestedAction, Topic,
};
use serde::Deserialize;
use serde::de::{MapAccess, Visitor, value::MapAccessDeserializer};
use std::fmt;
use std::marker::PhantomData;

// Keep positional arrays out of versioned JSON records. The canonical
// Classification type performs its validation after decoding named fields.
#[derive(Clone)]
pub struct Object<T>(pub T);

impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: serde::Deserializer<'de>>(decoder: D) -> Result<Self, D::Error> {
        struct Named<T>(PhantomData<T>);

        impl<'de, T: Deserialize<'de>> Visitor<'de> for Named<T> {
            type Value = Object<T>;

            fn expecting(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
                out.write_str("named fields")
            }

            fn visit_map<M: MapAccess<'de>>(self, map: M) -> Result<Self::Value, M::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }

        decoder.deserialize_map(Named(PhantomData))
    }
}

#[derive(Deserialize)]
pub enum ScopeVersion {
    #[serde(rename = "fdec-benchmark-run-scope/v1")]
    V1,
}

#[derive(Deserialize)]
pub enum PredictionVersion {
    #[serde(rename = "fdec-benchmark-predictions/v1")]
    V1,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Scope {
    pub schema: ScopeVersion,
    pub corpus_sha256: Digest,
    pub authority_sha256: Digest,
    pub predictions_sha256: Digest,
    pub target_sha256: Digest,
    pub config_sha256: Digest,
    pub purpose: Purpose,
    pub evidence: Object<Evidence>,
    pub languages: Option<Object<Languages>>,
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    SoftwareFixture,
    ModelPrediction,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Evidence {
    pub kind: Kind,
    pub review_sha256: Digest,
    pub issued_at_unix_s: Option<u64>,
    pub expires_at_unix_s: Option<u64>,
    pub probability_evidence_sha256: Option<Digest>,
    pub timing_evidence_sha256: Option<Digest>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Languages {
    pub review_sha256: Digest,
    pub cases: Vec<Object<LanguageCase>>,
}

#[derive(Clone, Copy, Deserialize, serde::Serialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "lowercase")]
pub enum Language {
    Ar,
    De,
    En,
    Es,
    Fr,
    Hi,
    It,
    Ja,
    Ko,
    Nl,
    Pl,
    Pt,
    Ru,
    Tr,
    Uk,
    Und,
    Zh,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LanguageCase {
    pub case_id: Digest,
    pub language: Language,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Predictions {
    pub schema: PredictionVersion,
    pub classification_schema_version: SchemaVersion,
    pub corpus_sha256: Digest,
    pub target_sha256: Digest,
    pub config_sha256: Digest,
    pub purpose: Purpose,
    pub kind: Kind,
    pub cases: Vec<Object<Prediction>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Prediction {
    pub case_id: Digest,
    pub classification: Object<PredictionClassification>,
    pub probabilities: Option<Object<Probabilities>>,
    pub elapsed_us: Option<u64>,
}

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PredictionClassification {
    pub schema_version: SchemaVersion,
    pub status: Status,
    pub topics: Vec<Topic>,
    pub priority: Priority,
    pub security: Object<Security>,
    pub suggested_action: SuggestedAction,
}

impl From<PredictionClassification> for Classification {
    fn from(row: PredictionClassification) -> Self {
        Self {
            schema_version: row.schema_version,
            status: row.status,
            topics: row.topics,
            priority: row.priority,
            security: row.security.0,
            suggested_action: row.suggested_action,
        }
    }
}

// Fixed point avoids negative, nonfinite and untyped confidence inputs.
#[derive(Clone, Copy, Deserialize)]
#[serde(try_from = "u32")]
pub struct Probability(pub u32);

impl TryFrom<u32> for Probability {
    type Error = &'static str;

    fn try_from(value: u32) -> Result<Self, Self::Error> {
        if value <= 1_000_000 {
            Ok(Self(value))
        } else {
            Err("invalid probability")
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Probabilities {
    pub topics: Option<[Probability; 12]>,
    pub spam: Option<Probability>,
    pub phishing: Option<Probability>,
    pub malware: Option<Probability>,
}

impl Probabilities {
    pub fn security(&self) -> [Option<Probability>; 3] {
        [self.spam, self.phishing, self.malware]
    }
}

// Read only these fields after successful FDEC-095 admission of the same
// immutable bytes. The upstream checker owns full corpus validation.
#[derive(Deserialize)]
pub struct GoldCorpus {
    pub cohort: Cohort,
    pub cases: Vec<GoldCase>,
}

#[derive(Deserialize, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Cohort {
    Synthetic,
    ConsentedReal,
}

#[derive(Deserialize)]
pub struct GoldCase {
    pub case_id: Digest,
    pub annotation: Classification,
    pub action_assessed: bool,
}
