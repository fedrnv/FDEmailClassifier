// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::time::{SystemTime, UNIX_EPOCH};

const BIN: &str = env!("CARGO_BIN_EXE_fdemailclassifier-private-benchmark");
const CORPUS: &str = include_str!("../../fixtures/spec-v1/corpus.json");
const AUTHORITY: &str = include_str!("../../fixtures/spec-v1/authority.json");
const MARKER: &str = "INVENTED-NONPUBLIC-CANARY";

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn snapshot(root: &Path) -> BTreeMap<PathBuf, Option<Vec<u8>>> {
    fn walk(base: &Path, path: &Path, entries: &mut BTreeMap<PathBuf, Option<Vec<u8>>>) {
        for entry in fs::read_dir(path).unwrap() {
            let path = entry.unwrap().path();
            let kind = fs::symlink_metadata(&path).unwrap().file_type();
            let bytes = kind.is_file().then(|| fs::read(&path).unwrap());
            entries.insert(path.strip_prefix(base).unwrap().to_path_buf(), bytes);
            if kind.is_dir() {
                walk(base, &path, entries);
            }
        }
    }
    let mut entries = BTreeMap::new();
    walk(root, root, &mut entries);
    entries
}

struct Fixture {
    root: PathBuf,
    workspace: PathBuf,
    authority_path: PathBuf,
    scope_path: PathBuf,
    corpus: Value,
    authority: Value,
    scope: Value,
    payload: Vec<u8>,
    time: u64,
}

impl Fixture {
    fn new(name: &str, private: bool) -> Self {
        // Cargo's surrounding target directory is managed by the test invocation.
        let root =
            Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("{name}-{}", std::process::id()));
        let workspace = root.join(MARKER);
        fs::create_dir_all(&workspace).unwrap();
        let authority_path = root.join("authority.json");
        let scope_path = root.join("scope.json");
        let mut corpus: Value = serde_json::from_str(CORPUS).unwrap();
        let mut authority: Value = serde_json::from_str(AUTHORITY).unwrap();
        let time = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_secs();
        let source = if private {
            // These are invented mock consent decisions, with no real message or rights.
            let cohort = "consented_real";
            corpus["cohort"] = json!(cohort);
            corpus["cases"][0]["cohort"] = json!(cohort);
            authority["purpose"] = json!("private_evaluation");
            authority["admissions"][0]["evaluation"] =
                authority["admissions"][0]["software_fixture"].clone();
            authority["admissions"][0]["consent"] = json!({
                "purpose": "evaluation",
                "decision": authority["admissions"][0]["evaluation"],
                "issued_at_unix_s": time - 60,
                "expires_at_unix_s": time + 3600,
            });
            "consented_modern"
        } else {
            "software_fixture"
        };
        let row = &corpus["cases"][0];
        let payload = serde_json::to_vec(&json!({
            "schema": "fdec-private-redacted-mail/v1",
            "subject": "合成的な件名",
            "body": format!("Private synthetic example. {MARKER}")
        }))
        .unwrap();
        let scope = json!({
            "schema": "fdec-private-benchmark-scope/v1",
            "workspace": workspace,
            "stage": "import",
            "purpose": authority["purpose"],
            "target_sha256": authority["training"]["target_sha256"],
            "source": source,
            "source_id_sha256": row["lineage"]["source_id_sha256"],
            "source_artifact_sha256": row["lineage"]["source_artifact_sha256"],
            "source_decision": "granted",
            "source_evidence_sha256": row["provenance_evidence_sha256"],
            "issued_at_unix_s": time - 60,
            "expires_at_unix_s": time + 3600,
            "redaction_reviews": [{
                "case_id": row["case_id"],
                "decision": "granted",
                "evidence_sha256": row["provenance_evidence_sha256"],
                "payload_sha256": hash(&payload)
            }]
        });
        corpus["cases"][0]["payload_sha256"] = json!(hash(&payload));
        Self {
            root,
            workspace,
            authority_path,
            scope_path,
            corpus,
            authority,
            scope,
            payload,
            time,
        }
    }

    fn sample_path(&self) -> PathBuf {
        let id = self.corpus["cases"][0]["case_id"].as_str().unwrap();
        self.workspace.join("samples").join(format!("{id}.json"))
    }

    fn seed_sample(&self) {
        fs::create_dir_all(self.workspace.join("samples")).unwrap();
        fs::write(self.sample_path(), &self.payload).unwrap();
    }

    fn seal(&mut self) {
        let corpus = serde_json::to_vec(&self.corpus).unwrap();
        self.authority["corpus_sha256"] = json!(hash(&corpus));
        let authority = serde_json::to_vec(&self.authority).unwrap();
        self.scope["corpus_sha256"] = json!(hash(&corpus));
        self.scope["authority_sha256"] = json!(hash(&authority));
        fs::write(self.workspace.join("corpus.json"), corpus).unwrap();
        fs::write(&self.authority_path, authority).unwrap();
        fs::write(&self.scope_path, serde_json::to_vec(&self.scope).unwrap()).unwrap();
    }

    fn command(
        &self,
        stage: &str,
        purpose: &str,
        scope_pin: Option<&str>,
        target: Option<&str>,
    ) -> Command {
        let pin = hash(&fs::read(&self.scope_path).unwrap());
        let mut command = Command::new(BIN);
        command
            .arg(stage)
            .arg(&self.workspace)
            .arg(&self.scope_path)
            .arg(scope_pin.unwrap_or(&pin))
            .arg(&self.authority_path)
            .arg(self.scope["authority_sha256"].as_str().unwrap())
            .arg(target.unwrap_or_else(|| self.scope["target_sha256"].as_str().unwrap()))
            .arg(purpose)
            .current_dir(&self.root);
        command
    }

    fn run(&self, stage: &str) -> Output {
        let before = snapshot(&self.root);
        let output = self
            .command(stage, self.scope["purpose"].as_str().unwrap(), None, None)
            .output()
            .unwrap();
        assert_eq!(snapshot(&self.root), before);
        output
    }
}

fn rejected(output: Output, reason: &str) {
    assert_eq!(output.status.code(), Some(2), "{output:?}");
    assert!(output.stdout.is_empty(), "{output:?}");
    assert_eq!(output.stderr, format!("{reason}\n").as_bytes());
}

fn accepted(output: Output, status: &str) {
    assert!(output.status.success(), "{output:?}");
    assert_eq!(output.stdout, format!("{status}\n").as_bytes());
    assert!(output.stderr.is_empty(), "{output:?}");
}

#[test]
fn import_and_fresh_annotation_snapshot_pass_without_outputs() {
    for (name, private) in [("fixture", false), ("mock_private", true)] {
        let mut fixture = Fixture::new(name, private);
        fixture.seed_sample();
        fixture.seal();
        accepted(fixture.run("import"), "import_verified");
        rejected(fixture.run("annotations"), "invalid_use_scope");

        // A trusted owner issues fresh pins for the new canonical annotation snapshot.
        let previous_scope_pin = hash(&fs::read(&fixture.scope_path).unwrap());
        fixture.corpus["cases"][0]["annotation"]["priority"] = json!("high");
        fixture.scope["stage"] = json!("annotations");
        fixture.seal();
        rejected(
            fixture
                .command(
                    "annotations",
                    fixture.scope["purpose"].as_str().unwrap(),
                    Some(&previous_scope_pin),
                    None,
                )
                .output()
                .unwrap(),
            "unbound_scope",
        );
        accepted(fixture.run("annotations"), "annotations_verified");
    }
    rejected(Command::new(BIN).output().unwrap(), "insufficient_data");
}

#[test]
fn denied_unknown_expired_and_unapproved_sources_stop_before_samples() {
    let mut fixture = Fixture::new("source_rejection", true);
    for (decision, reason) in [
        ("denied", "denied_source_scope"),
        ("unknown", "unknown_source_scope"),
        ("revoked", "revoked_source_scope"),
    ] {
        fixture.scope["source_decision"] = json!(decision);
        fixture.seal();
        rejected(fixture.run("import"), reason);
    }
    fixture.scope["source_decision"] = json!("granted");
    fixture.scope["expires_at_unix_s"] = json!(fixture.time);
    fixture.seal();
    rejected(fixture.run("import"), "expired_source_scope");
    fixture.scope["expires_at_unix_s"] = json!(fixture.time + 3600);
    for source in ["enron", "trec"] {
        fixture.scope["source"] = json!(source);
        fixture.seal();
        rejected(fixture.run("import"), "unsupported_source");
    }
    fixture.scope["source"] = json!("consented_modern");
    fixture.scope["source_evidence_sha256"] = Value::Null;
    fixture.seal();
    rejected(fixture.run("import"), "unknown_source_scope");
    fixture.scope["source_evidence_sha256"] =
        fixture.corpus["cases"][0]["provenance_evidence_sha256"].clone();
    fixture.scope["source_id_sha256"] = json!("1".repeat(64));
    fixture.seal();
    rejected(fixture.run("import"), "unbound_source");
    assert!(!fixture.workspace.join("samples").exists());
}

#[test]
fn current_consent_exact_target_and_coverage_precede_sample_access() {
    let mut fixture = Fixture::new("consent_rejection", true);
    let admitted = fixture.authority["admissions"][0].clone();
    fixture.authority["admissions"][0]["consent"] = Value::Null;
    fixture.seal();
    rejected(fixture.run("import"), "missing_consent");
    fixture.authority["admissions"][0] = admitted.clone();
    fixture.authority["admissions"][0]["consent"]["decision"]["status"] = json!("denied");
    fixture.seal();
    rejected(fixture.run("import"), "denied_rights");
    fixture.authority["admissions"][0] = admitted.clone();
    fixture.authority["admissions"][0]["consent"]["expires_at_unix_s"] = json!(fixture.time);
    fixture.seal();
    rejected(fixture.run("import"), "expired_consent");
    fixture.authority["admissions"][0] = admitted;
    fixture.authority["training"]["complete"] = json!(false);
    fixture.seal();
    rejected(fixture.run("import"), "missing_training_coverage");
    fixture.authority["training"]["complete"] = json!(true);
    fixture.seal();
    rejected(
        fixture
            .command("import", "private_evaluation", None, Some(&"2".repeat(64)))
            .output()
            .unwrap(),
        "invalid_use_scope",
    );
    rejected(
        fixture
            .command("import", "public_evaluation", None, None)
            .output()
            .unwrap(),
        "invalid_use_scope",
    );
    fs::write(&fixture.authority_path, MARKER).unwrap();
    rejected(fixture.run("import"), "unbound_authority");
    fixture.corpus["cases"][0]["cohort"] = json!("synthetic");
    fixture.seal();
    rejected(fixture.run("import"), "mixed_cohort");
    assert!(!fixture.workspace.join("samples").exists());
}

#[test]
fn redaction_scope_and_strict_payload_reject_without_echoing_content() {
    let mut fixture = Fixture::new("redaction_rejection", true);
    fixture.seal();
    let review = fixture.scope["redaction_reviews"][0].clone();
    fixture.scope["redaction_reviews"] = json!([]);
    fixture.seal();
    rejected(fixture.run("import"), "missing_redaction_review");
    fixture.scope["redaction_reviews"] = json!([review]);
    fixture.scope["redaction_reviews"][0]["payload_sha256"] = json!("3".repeat(64));
    fixture.seal();
    rejected(fixture.run("import"), "invalid_redaction_review");
    fixture.scope["redaction_reviews"][0]["payload_sha256"] = json!(hash(&fixture.payload));
    fixture.seal();
    fs::create_dir_all(fixture.workspace.join("samples")).unwrap();
    rejected(fixture.run("import"), "missing_payload");
    fs::write(fixture.sample_path(), MARKER).unwrap();
    rejected(fixture.run("import"), "payload_mismatch");

    let leaky = json!({
        "schema": "fdec-private-redacted-mail/v1",
        "subject": "Example",
        "body": "Invented body",
        "headers": {"authorization": MARKER}
    });
    fixture.payload = serde_json::to_vec(&leaky).unwrap();
    let pin = json!(hash(&fixture.payload));
    fixture.scope["redaction_reviews"][0]["payload_sha256"] = pin.clone();
    fixture.corpus["cases"][0]["payload_sha256"] = pin;
    fixture.seed_sample();
    fixture.seal();
    rejected(fixture.run("import"), "invalid_redacted_payload");

    fixture.payload = vec![b'x'; 128 * 1024 + 1];
    let pin = json!(hash(&fixture.payload));
    fixture.scope["redaction_reviews"][0]["payload_sha256"] = pin.clone();
    fixture.corpus["cases"][0]["payload_sha256"] = pin;
    fixture.seed_sample();
    fixture.seal();
    rejected(fixture.run("import"), "input_limit");
}

#[test]
fn malformed_annotations_and_unsafe_paths_never_pass() {
    let mut fixture = Fixture::new("path_rejection", false);
    fixture.scope["stage"] = json!("annotations");
    let clean = fixture.corpus.clone();
    fixture.corpus["cases"][0]["annotation"]["note"] = json!(MARKER);
    fixture.seal();
    rejected(fixture.run("annotations"), "malformed_corpus");
    fixture.corpus = clean;
    fixture.scope["workspace"] = json!(fixture.root.join("different_workspace"));
    fixture.seal();
    rejected(fixture.run("annotations"), "invalid_use_scope");
    fixture.scope["workspace"] = json!(fixture.workspace);
    fixture.seed_sample();
    fixture.seal();
    let extra = fixture
        .workspace
        .join("samples")
        .join(format!("{MARKER}.eml"));
    fs::write(&extra, MARKER).unwrap();
    rejected(fixture.run("annotations"), "unexpected_payload");
    fs::remove_file(extra).unwrap();
    fs::remove_file(fixture.sample_path()).unwrap();
    let target = fixture.root.join("unlisted.json");
    fs::write(&target, &fixture.payload).unwrap();
    #[cfg(windows)]
    std::os::windows::fs::symlink_file(&target, fixture.sample_path()).unwrap();
    #[cfg(unix)]
    std::os::unix::fs::symlink(&target, fixture.sample_path()).unwrap();
    rejected(fixture.run("annotations"), "unsafe_path");
}
