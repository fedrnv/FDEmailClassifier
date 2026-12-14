// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

const BIN: &str = env!("CARGO_BIN_EXE_fdemailclassifier-benchmark");
const CORPUS: &str = include_str!("../../fixtures/software-pack-v1/corpus.json");
const AUTHORITY: &str = include_str!("../../fixtures/software-pack-v1/authority.json");
const MARKER: &str = "INVENTED-NONPUBLIC-CANARY";

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn classification(
    status: &str,
    topics: &[&str],
    priority: &str,
    security: [&str; 3],
    action: &str,
) -> Value {
    json!({
        "schema_version": "1", "status": status, "topics": topics, "priority": priority,
        "security": {"spam": security[0], "phishing": security[1], "malware": security[2]},
        "suggested_action": action
    })
}

struct Fixture {
    root: PathBuf,
    corpus: Value,
    authority: Value,
    predictions: Value,
    scope: Value,
}

impl Fixture {
    fn new(name: &str) -> Self {
        // The entire Cargo target directory has a managed, disposable lifetime.
        let root = Path::new(env!("CARGO_TARGET_TMPDIR"))
            .join(MARKER)
            .join(name);
        fs::create_dir_all(&root).unwrap();
        let mut corpus: Value = serde_json::from_str(CORPUS).unwrap();
        let authority: Value = serde_json::from_str(AUTHORITY).unwrap();
        let target = &authority["training"]["target_sha256"];
        let config = hash(b"technical oracle configuration");
        let gold = [
            classification(
                "classified",
                &["work"],
                "low",
                ["flagged", "clear", "unknown"],
                "reply",
            ),
            classification(
                "classified",
                &["work", "travel"],
                "normal",
                ["clear", "clear", "unknown"],
                "archive",
            ),
            classification(
                "classified",
                &["travel"],
                "high",
                ["clear", "flagged", "unknown"],
                "reply",
            ),
            classification(
                "unknown",
                &[],
                "unknown",
                ["unknown", "unknown", "unknown"],
                "review",
            ),
        ];
        let predicted = [
            classification(
                "classified",
                &["work"],
                "low",
                ["flagged", "flagged", "unknown"],
                "reply",
            ),
            classification(
                "classified",
                &["travel", "finance"],
                "low",
                ["flagged", "clear", "unknown"],
                "review",
            ),
            classification(
                "abstained",
                &[],
                "unknown",
                ["unknown", "flagged", "unknown"],
                "review",
            ),
            classification(
                "classified",
                &["education"],
                "urgent",
                ["flagged", "flagged", "flagged"],
                "reply",
            ),
        ];
        let rows = corpus["cases"].as_array_mut().unwrap();
        let mut predictions = Vec::new();
        let mut languages = Vec::new();
        for (index, row) in rows.iter_mut().enumerate() {
            row["annotation"] = gold[index].clone();
            row["action_assessed"] = json!(index < 3);
            let topics = match index {
                0 => Some([900000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
                1 => Some([300000, 0, 0, 0, 1000000, 0, 0, 0, 0, 0, 0, 0]),
                _ => None,
            };
            let spam = [Some(900000), Some(300000), None, Some(1000000)][index];
            predictions.push(json!({
                "case_id": row["case_id"], "classification": predicted[index],
                "probabilities": {"topics": topics, "spam": spam},
                "elapsed_us": ([Some(100), Some(200), Some(400), None][index])
            }));
            if index < 3 {
                languages.push(
                    json!({"case_id": row["case_id"], "language": (["en", "en", "es"][index])}),
                );
            }
        }
        let predictions = json!({
            "schema": "fdec-benchmark-predictions/v1", "classification_schema_version": "1",
            "corpus_sha256": "", "target_sha256": target, "config_sha256": config,
            "purpose": "software_fixture", "kind": "software_fixture", "cases": predictions
        });
        let scope = json!({
            "schema": "fdec-benchmark-run-scope/v1", "corpus_sha256": "", "authority_sha256": "",
            "predictions_sha256": "", "target_sha256": target, "config_sha256": config,
            "purpose": "software_fixture", "evidence": {
                "kind": "software_fixture", "review_sha256": hash(b"invented arithmetic oracle"),
                "probability_evidence_sha256": hash(b"invented input probabilities"),
                "timing_evidence_sha256": hash(b"invented elapsed inputs")
            },
            "languages": {"review_sha256": hash(b"invented language tags"), "cases": languages}
        });
        Self {
            root,
            corpus,
            authority,
            predictions,
            scope,
        }
    }

    fn write(&mut self, overridden_predictions: Option<Vec<u8>>) -> [PathBuf; 4] {
        let paths = [
            "corpus.json",
            "authority.json",
            "scope.json",
            "predictions.json",
        ]
        .map(|name| self.root.join(name));
        let corpus = serde_json::to_vec(&self.corpus).unwrap();
        let corpus_hash = hash(&corpus);
        self.authority["corpus_sha256"] = json!(corpus_hash);
        self.predictions["corpus_sha256"] = json!(corpus_hash);
        self.scope["corpus_sha256"] = json!(corpus_hash);
        let authority = serde_json::to_vec(&self.authority).unwrap();
        self.scope["authority_sha256"] = json!(hash(&authority));
        let predictions = overridden_predictions
            .unwrap_or_else(|| serde_json::to_vec(&self.predictions).unwrap());
        self.scope["predictions_sha256"] = json!(hash(&predictions));
        let scope = serde_json::to_vec(&self.scope).unwrap();
        for (path, data) in paths.iter().zip([corpus, authority, scope, predictions]) {
            fs::write(path, data).unwrap();
        }
        paths
    }

    fn run(&mut self) -> Output {
        let files = self.write(None);
        execute(&files, None, "software_fixture")
    }
}

fn execute(paths: &[PathBuf; 4], pin: Option<&str>, purpose: &str) -> Output {
    let derived = hash(&fs::read(&paths[2]).unwrap());
    Command::new(BIN)
        .args(&paths[..3])
        .arg(pin.unwrap_or(&derived))
        .arg(&paths[3])
        .arg(purpose)
        .output()
        .unwrap()
}

fn accepted(output: &Output) -> Value {
    assert!(output.status.success(), "{:?}", output.stderr);
    assert!(output.stderr.is_empty());
    assert!(!String::from_utf8_lossy(&output.stdout).contains(MARKER));
    serde_json::from_slice(&output.stdout).unwrap()
}

fn rejected(output: Output, reason: &str) {
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
    assert_eq!(output.stderr, format!("{reason}\n").as_bytes());
}

fn close(actual: &Value, expected: f64) {
    assert!(
        (actual.as_f64().unwrap() - expected).abs() < 1e-12,
        "{actual} != {expected}"
    );
}

#[test]
fn arithmetic_and_reproducibility() {
    let mut f = Fixture::new("oracle");
    let a = f.run();
    let b = f.run();
    assert_eq!(a.stdout, b.stdout);
    assert_eq!(hash(&a.stdout), hash(&b.stdout));
    let report = accepted(&a);
    assert_eq!(report["status"], "software_fixture");
    assert_eq!(report["scope"], "local_only");
    assert_eq!(report["purpose"], "software_fixture");
    assert_eq!(report["cohort"], "synthetic");
    let m = &report["metrics"];
    assert_eq!(m["case_count"], 4);
    assert_eq!(m["language_counts"], json!({"en": 2, "es": 1, "und": 1}));
    for row in f.corpus["cases"].as_array().unwrap() {
        assert!(!String::from_utf8_lossy(&a.stdout).contains(row["case_id"].as_str().unwrap()));
    }
    let topics = &m["topics"];
    close(&topics["micro_f1"], 4.0 / 7.0);
    close(&topics["macro_f1_all_12"], 1.0 / 9.0);
    close(&topics["macro_f1_gold_supported"], 2.0 / 3.0);
    assert_eq!(topics["coverage"]["numerator"], 2);
    assert_eq!(topics["coverage"]["denominator"], 3);
    close(&topics["coverage"]["wilson_95"][0], 0.2076596008020477);
    close(&topics["coverage"]["wilson_95"][1], 0.9385080552796037);
    let work = &topics["categories"][0];
    assert_eq!(work["label"], "work");
    close(&work["f1"], 2.0 / 3.0);
    assert_eq!(
        work["confusion"],
        json!({"tp": 1, "fp": 0, "tn": 1, "fn": 1})
    );
    assert!(topics["categories"][1]["f1"].is_null());
    assert_eq!(
        topics["categories"][2]["confusion"],
        json!({"tp": 0, "fp": 1, "tn": 2, "fn": 0})
    );
    close(&topics["categories"][4]["f1"], 2.0 / 3.0);
    assert_eq!(topics["categories"][4]["calibration"]["bins"][9]["n"], 1);
    assert_eq!(
        m["priority_confusion"]["rows_gold_columns_predicted"],
        json!([
            [1, 0, 0, 0, 0],
            [1, 0, 0, 0, 0],
            [0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0]
        ])
    );
    assert_eq!(
        m["action_confusion"]["rows_gold_columns_predicted"][2],
        json!([0, 0, 1, 0, 1])
    );
    let spam = &m["security"][0];
    assert_eq!(
        spam["decided_confusion"],
        json!({"tp": 1,"fp": 1,"tn": 0,"fn": 0})
    );
    close(&spam["false_positive_rate_decided_clear"]["fraction"], 1.0);
    close(
        &spam["false_positive_rate_decided_clear"]["wilson_95"][0],
        0.20654931437723745,
    );
    assert_eq!(spam["false_positive_bounds_all_clear"], json!([0.5, 1.0]));
    let probability = &spam["calibration"];
    assert_eq!(probability["scored"], 2);
    assert_eq!(probability["assessed"], 3);
    close(&probability["brier"], 0.05);
    close(&probability["ece"], 0.2);
    assert_eq!(probability["bins"][3]["observed_frequency"], 0.0);
    assert_eq!(probability["bins"][9]["observed_frequency"], 1.0);
    let phishing = &m["security"][1];
    close(
        &phishing["false_positive_rate_decided_clear"]["fraction"],
        0.5,
    );
    assert_eq!(phishing["decided_confusion"]["tp"], 1); // retained on topical abstention
    assert!(m["security"][2]["false_positive_rate_decided_clear"]["wilson_95"].is_null());
    assert_eq!(m["timing"]["p50_us"], 200);
    assert_eq!(m["timing"]["p95_us"], 400);
    close(&m["timing"]["mean_us"], 700.0 / 3.0);
}

#[test]
fn no_inputs_and_zero_support() {
    let out = Command::new(BIN).output().unwrap();
    assert_eq!(
        accepted(&out),
        json!({"schema":"fdec-benchmark-report/v1","scope":"local_only","status":"insufficient_data"})
    );
    let mut f = Fixture::new("unsupported");
    for row in f.corpus["cases"].as_array_mut().unwrap() {
        row["annotation"] = classification("unknown", &[], "unknown", ["unknown"; 3], "review");
        row["action_assessed"] = json!(false);
    }
    for row in f.predictions["cases"].as_array_mut().unwrap() {
        row.as_object_mut().unwrap().remove("elapsed_us");
        row.as_object_mut().unwrap().remove("probabilities");
    }
    let metrics = &accepted(&f.run())["metrics"];
    assert!(metrics["topics"]["micro_f1"].is_null());
    assert!(metrics["topics"]["macro_f1_all_12"].is_null());
    assert!(metrics["topics"]["coverage"]["wilson_95"].is_null());
    assert_eq!(
        metrics["security"][0]["calibration"]["status"],
        "unavailable_no_assessed_probabilities"
    );
    assert_eq!(metrics["timing"]["status"], "unavailable_no_measurements");
}

#[test]
fn authority_is_checked_before_predictions() {
    let mut f = Fixture::new("rights");
    for (status, reason) in [("denied", "denied_rights"), ("unknown", "unknown_rights")] {
        f.authority["admissions"][0]["software_fixture"]["status"] = json!(status);
        let paths = f.write(None);
        fs::remove_file(&paths[3]).unwrap();
        rejected(execute(&paths, None, "software_fixture"), reason);
    }
    rejected(f.run(), "unknown_rights");
    let paths = f.write(None);
    rejected(
        execute(
            &paths,
            Some(&hash(b"submitter-selected pin")),
            "software_fixture",
        ),
        "unbound_scope",
    );
    rejected(execute(&paths, None, "public_evaluation"), "scope_mismatch");
}

#[test]
fn malformed_and_mismatched_metadata_is_redacted() {
    let mut f = Fixture::new("invalid");
    let paths = f.write(None);
    fs::write(&paths[0], MARKER).unwrap();
    rejected(execute(&paths, None, "software_fixture"), "unbound_corpus");
    let paths = f.write(None);
    fs::write(&paths[1], MARKER).unwrap();
    rejected(
        execute(&paths, None, "software_fixture"),
        "unbound_authority",
    );
    let paths = f.write(None);
    fs::write(&paths[3], MARKER).unwrap();
    rejected(
        execute(&paths, None, "software_fixture"),
        "unbound_predictions",
    );
    let paths = f.write(Some(format!(r#"{{"raw":"{MARKER}"}}"#).into_bytes()));
    rejected(
        execute(&paths, None, "software_fixture"),
        "malformed_predictions",
    );
    let paths = f.write(Some(vec![b' '; 16 * 1024 * 1024 + 1]));
    rejected(execute(&paths, None, "software_fixture"), "input_limit");
    f.predictions["cases"][0]["probabilities"]["spam"] = json!(1_000_001);
    rejected(f.run(), "malformed_predictions");
    f.predictions["cases"][0]["probabilities"]["spam"] = json!("0.9");
    rejected(f.run(), "malformed_predictions");
    f.predictions["cases"][0]["probabilities"]["spam"] = json!(900_000);
    f.predictions["cases"][0]["elapsed_us"] = json!(0);
    rejected(f.run(), "invalid_timing");
    f.predictions["cases"][0]["elapsed_us"] = json!(100);
    f.scope["evidence"]["probability_evidence_sha256"] = Value::Null;
    rejected(f.run(), "missing_measurement_evidence");
    f.scope["evidence"]["probability_evidence_sha256"] = json!(hash(b"probability review"));
    f.predictions["cases"][0]["classification"]["security"] = json!(["clear", "clear", "clear"]);
    rejected(f.run(), "malformed_predictions");
}

#[test]
fn exact_join_and_scope() {
    let mut f = Fixture::new("join");
    let original = f.predictions.clone();
    f.predictions["cases"][0]["case_id"] = f.predictions["cases"][1]["case_id"].clone();
    rejected(f.run(), "duplicate_prediction");
    f.predictions = original.clone();
    f.predictions["cases"][0]["case_id"] = json!(hash(b"unadmitted case"));
    rejected(f.run(), "case_coverage");
    f.predictions = original.clone();
    f.predictions["cases"].as_array_mut().unwrap().pop();
    rejected(f.run(), "case_coverage");
    f.predictions = original.clone();
    f.predictions["config_sha256"] = json!(hash(b"different config"));
    rejected(f.run(), "prediction_scope_mismatch");
    f.predictions = original;
    f.scope["languages"]["cases"][0]["language"] = json!(MARKER);
    rejected(f.run(), "malformed_scope");
    f.scope["languages"]["cases"][0]["language"] = json!("en");
    f.scope["languages"]["cases"][0]["case_id"] =
        f.scope["languages"]["cases"][1]["case_id"].clone();
    rejected(f.run(), "duplicate_language");
    f.scope["languages"]["cases"][0]["case_id"] = json!(hash(b"different case"));
    rejected(f.run(), "language_coverage");
    f.scope["evidence"]["kind"] = json!("model_prediction");
    rejected(f.run(), "scope_unavailable");
}

#[test]
fn checked_in_fixture_runs_with_expected_flags() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let paths = [
        root.join("../fixtures/software-pack-v1/corpus.json"),
        root.join("../fixtures/software-pack-v1/authority.json"),
        root.join("tests/fixtures/scope.json"),
        root.join("tests/fixtures/predictions.json"),
    ];
    let output = execute(
        &paths,
        Some(include_str!("fixtures/scope.sha256").trim()),
        "software_fixture",
    );
    assert_eq!(accepted(&output)["status"], "software_fixture");
}
