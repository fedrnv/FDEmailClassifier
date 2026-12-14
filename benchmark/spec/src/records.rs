// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_core::schema::{
    Classification, Priority, SchemaVersion, Security, Status, SuggestedAction, Topic,
};
use serde::Deserialize;
use serde::de::{Deserializer, MapAccess, Visitor, value::MapAccessDeserializer};
use std::fmt;
use std::marker::PhantomData;

// Derived struct deserializers also accept positional arrays. Every v1 record
// is a named JSON object, including embedded canonical classification objects.
pub(super) struct Object<T>(pub(super) T);

impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: Deserializer<'de>>(input: D) -> Result<Self, D::Error> {
        struct ObjectVisitor<T>(PhantomData<T>);

        impl<'de, T: Deserialize<'de>> Visitor<'de> for ObjectVisitor<T> {
            type Value = Object<T>;

            fn expecting(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
                out.write_str("a JSON object")
            }

            fn visit_map<A: MapAccess<'de>>(self, map: A) -> Result<Object<T>, A::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }

        input.deserialize_map(ObjectVisitor(PhantomData))
    }
}

#[derive(Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Deserialize)]
#[serde(try_from = "String")]
pub struct Digest(String);

impl TryFrom<String> for Digest {
    type Error = &'static str;

    fn try_from(value: String) -> Result<Self, Self::Error> {
        if value.len() == 64
            && value
                .bytes()
                .all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
        {
            Ok(Self(value))
        } else {
            Err("invalid digest")
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Purpose {
    SoftwareFixture,
    PrivateEvaluation,
    PublicEvaluation,
}

impl Purpose {
    pub fn from_code(value: &str) -> Option<Self> {
        match value {
            "software_fixture" => Some(Self::SoftwareFixture),
            "private_evaluation" => Some(Self::PrivateEvaluation),
            "public_evaluation" => Some(Self::PublicEvaluation),
            _ => None,
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Cohort {
    Synthetic,
    ConsentedReal,
}

#[derive(Deserialize)]
pub(super) enum CorpusVersion {
    #[serde(rename = "fdec-benchmark-corpus/v1")]
    V1,
}

#[derive(Deserialize)]
pub(super) enum AuthorityVersion {
    #[serde(rename = "fdec-benchmark-authority/v1")]
    V1,
}

#[derive(Deserialize)]
pub(super) enum LineageProfile {
    #[serde(rename = "fdec-training-splits-v1")]
    V1,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Corpus {
    #[serde(rename = "schema")]
    _schema: CorpusVersion,
    pub(super) cohort: Cohort,
    pub(super) cases: Vec<Object<Case>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Case {
    pub(super) case_id: Digest,
    pub(super) cohort: Cohort,
    #[serde(rename = "payload_sha256")]
    _payload_sha256: Digest,
    pub(super) lineage: Object<Lineage>,
    #[serde(rename = "provenance_evidence_sha256")]
    _provenance_evidence_sha256: Digest,
    pub(super) annotation: Object<Annotation>,
    pub(super) action_assessed: bool,
}

// Reuse the canonical types and invariants, with named JSON fields throughout.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Annotation {
    schema_version: SchemaVersion,
    status: Status,
    topics: Vec<Topic>,
    priority: Priority,
    security: Object<Security>,
    suggested_action: SuggestedAction,
}

impl Annotation {
    pub(super) fn valid(&self, action_assessed: bool) -> bool {
        if action_assessed && self.status != Status::Classified
            || !action_assessed && self.suggested_action != SuggestedAction::Review
        {
            return false;
        }
        Classification {
            schema_version: self.schema_version,
            status: self.status,
            topics: self.topics.clone(),
            priority: self.priority,
            security: self.security.0.clone(),
            suggested_action: self.suggested_action,
        }
        .validate()
        .is_ok()
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Lineage {
    pub(super) source_id_sha256: Digest,
    pub(super) source_artifact_sha256: Digest,
    pub(super) content_sha256: Digest,
    pub(super) thread_sha256: Vec<Digest>,
    pub(super) family_sha256: Vec<Digest>,
    pub(super) shingle_sha256: Vec<Digest>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Authority {
    #[serde(rename = "schema")]
    _schema: AuthorityVersion,
    #[serde(rename = "lineage_profile")]
    _lineage_profile: LineageProfile,
    pub(super) corpus_sha256: Digest,
    pub(super) purpose: Purpose,
    pub(super) training: Object<Training>,
    pub(super) admissions: Vec<Object<Admission>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Training {
    pub(super) target_sha256: Digest,
    pub(super) complete: bool,
    #[serde(rename = "coverage_evidence_sha256")]
    _coverage_evidence_sha256: Digest,
    pub(super) rows: Vec<Object<Lineage>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Admission {
    pub(super) case_id: Digest,
    #[serde(rename = "author_evidence_sha256")]
    _author_evidence_sha256: Digest,
    pub(super) software_fixture: Object<Decision>,
    pub(super) evaluation: Object<Decision>,
    pub(super) redistribution: Object<Decision>,
    pub(super) consent: Option<Object<Consent>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Decision {
    pub(super) status: DecisionStatus,
    pub(super) evidence_sha256: Option<Digest>,
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum DecisionStatus {
    Granted,
    Denied,
    Unknown,
}

#[derive(Deserialize)]
pub(super) enum ConsentPurpose {
    #[serde(rename = "evaluation")]
    Evaluation,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Consent {
    #[serde(rename = "purpose")]
    _purpose: ConsentPurpose,
    pub(super) decision: Object<Decision>,
    pub(super) issued_at_unix_s: u64,
    pub(super) expires_at_unix_s: u64,
}
