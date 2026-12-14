// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

//! Local, metadata-only admission for a pinned benchmark corpus.
mod records;

pub use records::{Digest, Purpose};

use records::{Admission, Authority, Cohort, Corpus, Decision, DecisionStatus, Lineage, Object};
use sha2::{Digest as _, Sha256};
use std::collections::{BTreeSet, HashMap, HashSet};

pub const MAX_DOCUMENT_BYTES: usize = 64 * 1024 * 1024;
const MAX_SHINGLES: usize = 4096;
const MAX_RELATIONSHIPS: usize = 64;
const MAX_NEAR_COMPARISONS: usize = 2_000_000;
const MAX_TIMESTAMP: u64 = 253_402_300_799;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rejection {
    UnreadableInput,
    InputLimit,
    MalformedCorpus,
    MalformedAuthority,
    MalformedAnnotation,
    UnboundAuthority,
    UnboundCorpus,
    MissingTrainingCoverage,
    InsufficientData,
    MixedCohort,
    UnavailableCohort,
    DuplicateCase,
    MissingAdmission,
    InvalidAdmission,
    UnknownRights,
    DeniedRights,
    MissingConsent,
    InvalidConsent,
    ExpiredConsent,
    InvalidLineage,
    TrainingOverlap,
    DuplicateContent,
    ComparisonLimit,
}

impl Rejection {
    pub fn code(self) -> &'static str {
        match self {
            Self::UnreadableInput => "unreadable_input",
            Self::InputLimit => "input_limit",
            Self::MalformedCorpus => "malformed_corpus",
            Self::MalformedAuthority => "malformed_authority",
            Self::MalformedAnnotation => "malformed_annotation",
            Self::UnboundAuthority => "unbound_authority",
            Self::UnboundCorpus => "unbound_corpus",
            Self::MissingTrainingCoverage => "missing_training_coverage",
            Self::InsufficientData => "insufficient_data",
            Self::MixedCohort => "mixed_cohort",
            Self::UnavailableCohort => "unavailable_cohort",
            Self::DuplicateCase => "duplicate_case",
            Self::MissingAdmission => "missing_admission",
            Self::InvalidAdmission => "invalid_admission",
            Self::UnknownRights => "unknown_rights",
            Self::DeniedRights => "denied_rights",
            Self::MissingConsent => "missing_consent",
            Self::InvalidConsent => "invalid_consent",
            Self::ExpiredConsent => "expired_consent",
            Self::InvalidLineage => "invalid_lineage",
            Self::TrainingOverlap => "training_overlap",
            Self::DuplicateContent => "duplicate_content",
            Self::ComparisonLimit => "comparison_limit",
        }
    }
}

/// The operator obtains these values from protected current authority, outside
/// the supplied files. `now_unix_s` is the actual UTC evaluation clock.
pub struct TrustedInputs<'a> {
    pub authority_sha256: &'a Digest,
    pub target_sha256: &'a Digest,
    pub purpose: Purpose,
    pub now_unix_s: u64,
}

/// Validate the supplied exact bytes without returning case-level metadata.
pub fn check(
    corpus_bytes: &[u8],
    authority_bytes: &[u8],
    trusted: TrustedInputs<'_>,
) -> Result<(), Rejection> {
    if [corpus_bytes, authority_bytes]
        .iter()
        .any(|data| data.len() > MAX_DOCUMENT_BYTES)
    {
        return Err(Rejection::InputLimit);
    }
    if digest(authority_bytes) != *trusted.authority_sha256 {
        return Err(Rejection::UnboundAuthority);
    }
    let Object(authority): Object<Authority> =
        serde_json::from_slice(authority_bytes).map_err(|_| Rejection::MalformedAuthority)?;
    if digest(corpus_bytes) != authority.corpus_sha256 {
        return Err(Rejection::UnboundCorpus);
    }
    if !authority.training.0.complete
        || authority.training.0.rows.is_empty()
        || authority.training.0.target_sha256 != *trusted.target_sha256
    {
        return Err(Rejection::MissingTrainingCoverage);
    }
    if trusted.purpose != authority.purpose {
        return Err(Rejection::InvalidAdmission);
    }

    let Object(corpus): Object<Corpus> =
        serde_json::from_slice(corpus_bytes).map_err(|_| Rejection::MalformedCorpus)?;
    if corpus.cases.is_empty() {
        return Err(Rejection::InsufficientData);
    }
    if corpus.cohort == Cohort::ConsentedReal && trusted.purpose != Purpose::PrivateEvaluation {
        return Err(Rejection::UnavailableCohort);
    }

    let mut admissions = HashMap::new();
    for Object(admission) in &authority.admissions {
        if admissions.insert(&admission.case_id, admission).is_some() {
            return Err(Rejection::InvalidAdmission);
        }
    }
    let mut case_ids = HashSet::new();
    for Object(case) in &corpus.cases {
        if case.cohort != corpus.cohort {
            return Err(Rejection::MixedCohort);
        }
        if !case_ids.insert(&case.case_id) {
            return Err(Rejection::DuplicateCase);
        }
        if !case.annotation.0.valid(case.action_assessed) {
            return Err(Rejection::MalformedAnnotation);
        }
        let admission = admissions
            .remove(&case.case_id)
            .ok_or(Rejection::MissingAdmission)?;
        check_admission(admission, corpus.cohort, &trusted)?;
    }
    if !admissions.is_empty() {
        return Err(Rejection::InvalidAdmission);
    }

    check_overlap(&corpus, &authority)
}

fn digest(bytes: &[u8]) -> Digest {
    // SHA-256's lower-hex representation always meets the digest contract.
    Digest::try_from(format!("{:x}", Sha256::digest(bytes))).expect("SHA-256 encoding")
}

fn grant(decision: &Decision) -> Result<(), Rejection> {
    match (decision.status, decision.evidence_sha256.as_ref()) {
        (DecisionStatus::Granted, Some(_)) => Ok(()),
        (DecisionStatus::Denied, _) => Err(Rejection::DeniedRights),
        _ => Err(Rejection::UnknownRights),
    }
}

fn check_admission(
    admission: &Admission,
    cohort: Cohort,
    trusted: &TrustedInputs<'_>,
) -> Result<(), Rejection> {
    match trusted.purpose {
        Purpose::SoftwareFixture => grant(&admission.software_fixture.0)?,
        Purpose::PrivateEvaluation => grant(&admission.evaluation.0)?,
        Purpose::PublicEvaluation => {
            grant(&admission.evaluation.0)?;
            grant(&admission.redistribution.0)?;
        }
    }
    match (cohort, &admission.consent) {
        (Cohort::Synthetic, None) => Ok(()),
        (Cohort::Synthetic, Some(_)) => Err(Rejection::InvalidConsent),
        (Cohort::ConsentedReal, None) => Err(Rejection::MissingConsent),
        (Cohort::ConsentedReal, Some(Object(consent))) => {
            grant(&consent.decision.0)?;
            if trusted.now_unix_s == 0
                || trusted.now_unix_s > MAX_TIMESTAMP
                || consent.issued_at_unix_s == 0
                || consent.issued_at_unix_s >= consent.expires_at_unix_s
                || consent.expires_at_unix_s > MAX_TIMESTAMP
                || trusted.now_unix_s < consent.issued_at_unix_s
            {
                return Err(Rejection::InvalidConsent);
            }
            if trusted.now_unix_s >= consent.expires_at_unix_s {
                return Err(Rejection::ExpiredConsent);
            }
            Ok(())
        }
    }
}

fn strictly_sorted(values: &[Digest]) -> bool {
    values.windows(2).all(|pair| pair[0] < pair[1])
}

fn validate_lineage(row: &Lineage) -> Result<(), Rejection> {
    if row.shingle_sha256.is_empty()
        || row.shingle_sha256.len() > MAX_SHINGLES
        || row.thread_sha256.len() > MAX_RELATIONSHIPS
        || row.family_sha256.len() > MAX_RELATIONSHIPS
        || !strictly_sorted(&row.shingle_sha256)
        || !strictly_sorted(&row.thread_sha256)
        || !strictly_sorted(&row.family_sha256)
    {
        return Err(Rejection::InvalidLineage);
    }
    Ok(())
}

#[derive(Default)]
struct LineageKeys<'a> {
    source: HashSet<&'a Digest>,
    artifact: HashSet<&'a Digest>,
    content: HashSet<&'a Digest>,
    thread: HashSet<&'a Digest>,
    family: HashSet<&'a Digest>,
}

impl<'a> LineageKeys<'a> {
    fn insert(&mut self, row: &'a Lineage) {
        self.source.insert(&row.source_id_sha256);
        self.artifact.insert(&row.source_artifact_sha256);
        self.content.insert(&row.content_sha256);
        self.thread.extend(&row.thread_sha256);
        self.family.extend(&row.family_sha256);
    }

    fn overlaps(&self, row: &Lineage) -> bool {
        self.source.contains(&row.source_id_sha256)
            || self.artifact.contains(&row.source_artifact_sha256)
            || self.content.contains(&row.content_sha256)
            || row.thread_sha256.iter().any(|id| self.thread.contains(id))
            || row.family_sha256.iter().any(|id| self.family.contains(id))
    }
}

#[derive(Default)]
struct Shingles<'a> {
    rows: Vec<&'a [Digest]>,
    postings: HashMap<&'a Digest, Vec<usize>>,
}

impl<'a> Shingles<'a> {
    fn insert(&mut self, row: &'a Lineage) {
        let index = self.rows.len();
        self.rows.push(&row.shingle_sha256);
        for digest in &row.shingle_sha256 {
            self.postings.entry(digest).or_default().push(index);
        }
    }

    fn overlaps(&self, row: &Lineage, comparisons: &mut usize) -> Result<bool, Rejection> {
        let mut candidates = BTreeSet::new();
        for digest in &row.shingle_sha256 {
            if let Some(indexes) = self.postings.get(digest) {
                for index in indexes {
                    candidates.insert(*index);
                    if candidates.len() > MAX_NEAR_COMPARISONS - *comparisons {
                        return Err(Rejection::ComparisonLimit);
                    }
                }
            }
        }
        for index in candidates {
            *comparisons += 1;
            let left = &row.shingle_sha256;
            let right = self.rows[index];
            let common = left
                .iter()
                .filter(|value| right.binary_search(value).is_ok())
                .count();
            if common * 5 >= (left.len() + right.len() - common) * 4 {
                return Ok(true);
            }
        }
        Ok(false)
    }
}

fn check_overlap(corpus: &Corpus, authority: &Authority) -> Result<(), Rejection> {
    let mut training_keys = LineageKeys::default();
    let mut training_shingles = Shingles::default();
    for Object(row) in &authority.training.0.rows {
        validate_lineage(row)?;
        training_keys.insert(row);
        training_shingles.insert(row);
    }

    let mut seen_content = HashSet::new();
    let mut seen_shingles = Shingles::default();
    let mut comparisons = 0;
    for Object(case) in &corpus.cases {
        let row = &case.lineage.0;
        validate_lineage(row)?;
        if training_keys.overlaps(row) || training_shingles.overlaps(row, &mut comparisons)? {
            return Err(Rejection::TrainingOverlap);
        }
        if !seen_content.insert(&row.content_sha256)
            || seen_shingles.overlaps(row, &mut comparisons)?
        {
            return Err(Rejection::DuplicateContent);
        }
        seen_shingles.insert(row);
    }
    Ok(())
}

#[cfg(test)]
mod tests;
