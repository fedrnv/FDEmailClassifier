// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

mod input;
#[path = "../../metrics/v1.rs"]
mod metrics;

use fdemailclassifier_benchmark_spec::{Digest, MAX_DOCUMENT_BYTES, Purpose, TrustedInputs, check};
use input::{GoldCorpus, Kind, Language, Object, Predictions, Scope};
use serde::{Deserialize, Serialize};
use sha2::{Digest as _, Sha256};
use std::collections::{BTreeMap, HashMap};
use std::ffi::OsString;
use std::fs::File;
use std::io::{self, Read, Write};
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_CASES: usize = 10_000;
const MAX_SCOPE_BYTES: usize = 2 * 1024 * 1024;
const MAX_PREDICTION_BYTES: usize = 16 * 1024 * 1024;
const MAX_ELAPSED_US: u64 = 3_600_000_000;
const MAX_UNIX_S: u64 = 253_402_300_799;

fn digest(bytes: &[u8]) -> Digest {
    Digest::try_from(format!("{:x}", Sha256::digest(bytes))).expect("SHA-256 encoding")
}

fn read(arg: &OsString, limit: usize) -> Result<Vec<u8>, &'static str> {
    let path = Path::new(arg);
    if !local_path(path) {
        return Err("unreadable_input");
    }
    // A trusted owner controls immutable, local paths and their ancestors.
    let metadata = path.symlink_metadata().map_err(|_| "unreadable_input")?;
    if !metadata.is_file() || linked(&metadata) {
        return Err("unreadable_input");
    }
    if metadata.len() > limit as u64 {
        return Err("input_limit");
    }
    let file = File::open(path).map_err(|_| "unreadable_input")?;
    let mut bytes = Vec::new();
    file.take(limit as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "unreadable_input")?;
    if bytes.len() > limit {
        return Err("input_limit");
    }
    Ok(bytes)
}

#[cfg(windows)]
fn local_path(path: &Path) -> bool {
    use std::path::{Component, Prefix};
    path.is_absolute()
        && matches!(
            path.components().next(),
            Some(Component::Prefix(prefix)) if matches!(prefix.kind(), Prefix::Disk(_))
        )
}

#[cfg(not(windows))]
fn local_path(path: &Path) -> bool {
    path.is_absolute()
}

#[cfg(windows)]
fn linked(metadata: &std::fs::Metadata) -> bool {
    use std::os::windows::fs::MetadataExt;
    metadata.file_attributes() & 0x400 != 0
}

#[cfg(not(windows))]
fn linked(metadata: &std::fs::Metadata) -> bool {
    metadata.file_type().is_symlink()
}

#[derive(Serialize)]
struct Report {
    schema: &'static str,
    scope: &'static str,
    status: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    purpose: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    cohort: Option<input::Cohort>,
    #[serde(skip_serializing_if = "Option::is_none")]
    metrics: Option<metrics::Metrics>,
}

impl Report {
    fn unavailable() -> Self {
        Self {
            schema: "fdec-benchmark-report/v1",
            scope: "local_only",
            status: "insufficient_data",
            purpose: None,
            cohort: None,
            metrics: None,
        }
    }
}

fn now() -> Result<u64, &'static str> {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|elapsed| elapsed.as_secs())
        .map_err(|_| "scope_unavailable")
}

fn scope_window(
    purpose: Purpose,
    kind: Kind,
    issued_at_unix_s: Option<u64>,
    expires_at_unix_s: Option<u64>,
    now: u64,
) -> Result<(), &'static str> {
    match (purpose, kind, issued_at_unix_s, expires_at_unix_s) {
        (Purpose::SoftwareFixture, Kind::SoftwareFixture, None, None) => Ok(()),
        (
            Purpose::PrivateEvaluation | Purpose::PublicEvaluation,
            Kind::ModelPrediction,
            Some(issued),
            Some(expires),
        ) if issued > 0 && issued <= now && now < expires && expires <= MAX_UNIX_S => Ok(()),
        _ => Err("scope_unavailable"),
    }
}

// Read time bounds from the already admitted immutable authority. All other
// consent checks and exact-case joins belong to the FDEC-095 checker.
#[derive(Deserialize)]
struct AuthorityWindows {
    admissions: Vec<AdmissionWindow>,
}

#[derive(Deserialize)]
struct AdmissionWindow {
    consent: Option<ConsentWindow>,
}

#[derive(Deserialize)]
struct ConsentWindow {
    issued_at_unix_s: u64,
    expires_at_unix_s: u64,
}

fn confirm_evaluation_window(
    scope_path: &OsString,
    scope_pin: &Digest,
    authority_path: &OsString,
    authority_pin: &Digest,
    scope_window_endpoints: (Option<u64>, Option<u64>),
    purpose: Purpose,
) -> Result<(), &'static str> {
    if digest(&read(scope_path, MAX_SCOPE_BYTES)?) != *scope_pin {
        return Err("unbound_scope");
    }
    let bytes = read(authority_path, MAX_DOCUMENT_BYTES)?;
    if digest(&bytes) != *authority_pin {
        return Err("unbound_authority");
    }
    let authority: AuthorityWindows =
        serde_json::from_slice(&bytes).map_err(|_| "malformed_authority")?;
    let final_time = now()?;
    scope_window(
        purpose,
        Kind::ModelPrediction,
        scope_window_endpoints.0,
        scope_window_endpoints.1,
        final_time,
    )?;
    for case in authority.admissions {
        if let Some(window) = case.consent {
            if final_time < window.issued_at_unix_s {
                return Err("invalid_consent");
            }
            if final_time >= window.expires_at_unix_s {
                return Err("expired_consent");
            }
        }
    }
    Ok(())
}

fn evaluate(args: &[OsString]) -> Result<Report, &'static str> {
    if args.is_empty() {
        return Ok(Report::unavailable());
    }
    let [
        corpus,
        authority,
        scope_path,
        scope_pin,
        predictions,
        purpose,
    ] = args
    else {
        return Err("invalid_arguments");
    };
    let pin = Digest::try_from(scope_pin.to_str().ok_or("invalid_arguments")?.to_owned())
        .map_err(|_| "invalid_arguments")?;
    let requested = purpose
        .to_str()
        .and_then(Purpose::from_code)
        .ok_or("invalid_arguments")?;
    let bytes = read(scope_path, MAX_SCOPE_BYTES)?;
    if digest(&bytes) != pin {
        return Err("unbound_scope");
    }
    let Object(Scope {
        schema: input::ScopeVersion::V1,
        corpus_sha256,
        authority_sha256,
        predictions_sha256,
        target_sha256,
        config_sha256,
        purpose,
        evidence:
            Object(input::Evidence {
                kind,
                review_sha256: _review,
                issued_at_unix_s,
                expires_at_unix_s,
                probability_evidence_sha256,
                timing_evidence_sha256,
            }),
        languages,
    }) = serde_json::from_slice(&bytes).map_err(|_| "malformed_scope")?;
    if purpose != requested {
        return Err("scope_mismatch");
    }
    let started = now()?;
    scope_window(purpose, kind, issued_at_unix_s, expires_at_unix_s, started)?;

    let gold_bytes = read(corpus, MAX_DOCUMENT_BYTES)?;
    if digest(&gold_bytes) != corpus_sha256 {
        return Err("unbound_corpus");
    }
    check(
        &gold_bytes,
        &read(authority, MAX_DOCUMENT_BYTES)?,
        TrustedInputs {
            authority_sha256: &authority_sha256,
            target_sha256: &target_sha256,
            purpose,
            now_unix_s: started,
        },
    )
    .map_err(|e| e.code())?;
    let gold: GoldCorpus = serde_json::from_slice(&gold_bytes).map_err(|_| "malformed_corpus")?;
    if gold.cases.len() > MAX_CASES {
        return Err("input_limit");
    }

    let bytes = read(predictions, MAX_PREDICTION_BYTES)?;
    if digest(&bytes) != predictions_sha256 {
        return Err("unbound_predictions");
    }
    let Object(Predictions {
        schema: input::PredictionVersion::V1,
        classification_schema_version: fdemailclassifier_core::schema::SchemaVersion::V1,
        corpus_sha256: predicted_corpus,
        target_sha256: predicted_target,
        config_sha256: predicted_config,
        purpose: predicted_purpose,
        kind: predicted_kind,
        cases,
    }) = serde_json::from_slice(&bytes).map_err(|_| "malformed_predictions")?;
    if predicted_corpus != corpus_sha256
        || predicted_target != target_sha256
        || predicted_config != config_sha256
        || predicted_purpose != purpose
        || predicted_kind != kind
    {
        return Err("prediction_scope_mismatch");
    }
    if cases.len() != gold.cases.len() {
        return Err("case_coverage");
    }

    let mut predictions = HashMap::with_capacity(cases.len());
    for Object(row) in cases {
        fdemailclassifier_core::schema::Classification::from(row.classification.0.clone())
            .validate()
            .map_err(|_| "malformed_predictions")?;
        if row
            .elapsed_us
            .is_some_and(|us| us == 0 || us > MAX_ELAPSED_US)
        {
            return Err("invalid_timing");
        }
        if row.elapsed_us.is_some() && timing_evidence_sha256.is_none()
            || row.probabilities.is_some() && probability_evidence_sha256.is_none()
        {
            return Err("missing_measurement_evidence");
        }
        if predictions.insert(row.case_id.clone(), row).is_some() {
            return Err("duplicate_prediction");
        }
    }
    let mut language_cases = HashMap::new();
    if let Some(Object(reviewed)) = languages {
        let _review = reviewed.review_sha256;
        if reviewed.cases.len() > gold.cases.len() {
            return Err("language_coverage");
        }
        for Object(entry) in reviewed.cases {
            if language_cases
                .insert(entry.case_id, entry.language)
                .is_some()
            {
                return Err("duplicate_language");
            }
        }
    }
    let mut pairs = BTreeMap::new();
    for truth in gold.cases {
        let prediction = predictions.remove(&truth.case_id).ok_or("case_coverage")?;
        let language = language_cases
            .remove(&truth.case_id)
            .unwrap_or(Language::Und);
        pairs.insert(truth.case_id.clone(), (truth, prediction, language));
    }
    if !language_cases.is_empty() {
        return Err("language_coverage");
    }

    let metrics = metrics::summarize(pairs.into_values());
    if purpose != Purpose::SoftwareFixture {
        confirm_evaluation_window(
            scope_path,
            &pin,
            authority,
            &authority_sha256,
            (issued_at_unix_s, expires_at_unix_s),
            purpose,
        )?;
    }

    Ok(Report {
        schema: "fdec-benchmark-report/v1",
        scope: "local_only",
        status: match purpose {
            Purpose::SoftwareFixture => "software_fixture",
            Purpose::PrivateEvaluation | Purpose::PublicEvaluation => "evaluation",
        },
        purpose: Some(match purpose {
            Purpose::SoftwareFixture => "software_fixture",
            Purpose::PrivateEvaluation => "private_evaluation",
            Purpose::PublicEvaluation => "public_evaluation",
        }),
        cohort: Some(gold.cohort),
        metrics: Some(metrics),
    })
}

fn main() -> std::process::ExitCode {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let result = evaluate(&args).and_then(|report| {
        let mut bytes = serde_json::to_vec(&report).map_err(|_| "output_failure")?;
        bytes.push(b'\n');
        io::stdout()
            .lock()
            .write_all(&bytes)
            .map_err(|_| "output_failure")
    });
    match result {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(reason) => {
            // Diagnostics intentionally contain no source bytes or case data.
            let _ = writeln!(io::stderr().lock(), "{reason}");
            std::process::ExitCode::from(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Kind, Purpose, scope_window};

    #[test]
    fn evaluation_requires_current_model_evidence() {
        let private = Purpose::PrivateEvaluation;
        let model = Kind::ModelPrediction;
        assert!(scope_window(private, model, Some(41), Some(43), 41).is_ok());
        assert!(scope_window(private, model, Some(41), Some(43), 42).is_ok());
        assert_eq!(
            scope_window(private, model, Some(41), Some(43), 43),
            Err("scope_unavailable")
        );
        assert_eq!(
            scope_window(private, model, Some(41), Some(43), 40),
            Err("scope_unavailable")
        );
        assert_eq!(
            scope_window(private, model, None, None, 42),
            Err("scope_unavailable")
        );
        assert_eq!(
            scope_window(private, Kind::SoftwareFixture, None, None, 42),
            Err("scope_unavailable")
        );
    }
}
