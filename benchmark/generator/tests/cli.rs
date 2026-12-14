// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

const AUTHORITY_PIN: &str = "e7c098cbf56597dd324f7c45f383aa11755bb5e6e6d783dc36cc715d4e3d061e";
const TARGET_PIN: &str = "0d1d4d7fb66540a1f8b8129511a366d8b908a5b64271477f4e34e46c63950b99";
const SOFTWARE: &str = "software_fixture";
const PUBLIC: &str = "public_evaluation";
const FIXTURE: &str = "../fixtures/software-pack-v1";

fn fixture() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join(FIXTURE)
}

fn run(
    corpus: &Path,
    authority: &Path,
    pin: &str,
    target: &str,
    purpose: &str,
    samples: Option<&Path>,
) -> Output {
    Command::new(env!("CARGO_BIN_EXE_fdemailclassifier-benchmark-pack"))
        .arg(corpus)
        .arg(authority)
        .args([pin, target, purpose])
        .args(samples)
        .output()
        .unwrap()
}

fn passed(output: Output, status: &str) {
    assert!(output.status.success(), "{:?}", output);
    assert_eq!(output.stdout, format!("{status}\n").as_bytes());
    assert!(output.stderr.is_empty());
}

fn rejected(output: Output, reason: &str) {
    assert_eq!(output.status.code(), Some(2), "{:?}", output);
    assert!(output.stdout.is_empty());
    assert_eq!(output.stderr, format!("{reason}\n").as_bytes());
}

fn scratch(name: &str) -> PathBuf {
    // The test runner owns the surrounding disposable Cargo target directory.
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join(name);
    fs::create_dir_all(&path).unwrap();
    path
}

#[test]
fn pinned_pack_checks_metadata_then_exact_multilingual_sample_bytes() {
    let fixture = fixture();
    let corpus = fixture.join("corpus.json");
    let authority = fixture.join("authority.json");
    for (samples, status) in [
        (None, "metadata_accepted"),
        (Some(fixture.join("samples")), "payloads_verified"),
    ] {
        passed(
            run(
                &corpus,
                &authority,
                AUTHORITY_PIN,
                TARGET_PIN,
                SOFTWARE,
                samples.as_deref(),
            ),
            status,
        );
    }

    let samples = scratch("tampered_samples");
    let mut snapshot = Vec::new();
    let mut source_files: Vec<_> = fs::read_dir(fixture.join("samples"))
        .unwrap()
        .map(|entry| entry.unwrap().path())
        .collect();
    source_files.sort();
    assert_eq!(source_files.len(), 4);
    for source in &source_files {
        let destination = samples.join(source.file_name().unwrap());
        let mut bytes = fs::read(source).unwrap();
        if source == source_files.last().unwrap() {
            bytes.extend_from_slice(b"synthetic-payload-that-must-not-be-echoed");
        }
        fs::write(&destination, &bytes).unwrap();
        snapshot.push((destination, bytes));
    }
    rejected(
        run(
            &corpus,
            &authority,
            AUTHORITY_PIN,
            TARGET_PIN,
            SOFTWARE,
            Some(&samples),
        ),
        "payload_mismatch",
    );
    assert_eq!(fs::read_dir(&samples).unwrap().count(), snapshot.len());
    for (path, bytes) in &snapshot {
        assert_eq!(fs::read(path).unwrap(), bytes.as_slice());
    }
    let unlisted = samples.join("unlisted-synthetic-sample.json");
    fs::write(&unlisted, b"unlisted-synthetic-payload").unwrap();
    rejected(
        run(
            &corpus,
            &authority,
            AUTHORITY_PIN,
            TARGET_PIN,
            SOFTWARE,
            Some(&samples),
        ),
        "unexpected_payload",
    );
    assert_eq!(fs::read(&unlisted).unwrap(), b"unlisted-synthetic-payload");
    rejected(
        run(
            &corpus,
            &authority,
            AUTHORITY_PIN,
            TARGET_PIN,
            SOFTWARE,
            Some(&samples.join("missing")),
        ),
        "unreadable_payload",
    );
}

#[test]
fn rejects_unknown_rights_and_overlaps_before_accessing_samples() {
    let fixture = fixture();
    let corpus_path = fixture.join("corpus.json");
    let authority_path = fixture.join("authority.json");
    let corpus: Value = serde_json::from_slice(&fs::read(&corpus_path).unwrap()).unwrap();
    let authority: Value = serde_json::from_slice(&fs::read(&authority_path).unwrap()).unwrap();
    let samples = fixture.join("unavailable-sample-location");
    rejected(
        run(
            &corpus_path,
            &authority_path,
            AUTHORITY_PIN,
            TARGET_PIN,
            PUBLIC,
            Some(&samples),
        ),
        "invalid_admission",
    );
    rejected(
        run(
            &corpus_path,
            &authority_path,
            TARGET_PIN,
            TARGET_PIN,
            SOFTWARE,
            Some(&samples),
        ),
        "unbound_authority",
    );
    rejected(
        run(
            &corpus_path,
            &authority_path,
            AUTHORITY_PIN,
            AUTHORITY_PIN,
            SOFTWARE,
            Some(&samples),
        ),
        "missing_training_coverage",
    );

    let scratch = scratch("rejected_metadata");
    let mutated = scratch.join("synthetic-authority.json");
    let reject = |change: &dyn Fn(&mut Value), purpose, reason| {
        let mut copy = authority.clone();
        change(&mut copy);
        let bytes = serde_json::to_vec(&copy).unwrap();
        fs::write(&mutated, &bytes).unwrap();
        // Test-only authority pin to exercise a deliberately rejected document.
        let pin = format!("{:x}", Sha256::digest(&bytes));
        rejected(
            run(
                &corpus_path,
                &mutated,
                &pin,
                TARGET_PIN,
                purpose,
                Some(&samples),
            ),
            reason,
        );
        assert_eq!(fs::read(&mutated).unwrap(), bytes);
    };
    reject(
        &|a| {
            a["admissions"].as_array_mut().unwrap().remove(0);
        },
        SOFTWARE,
        "missing_admission",
    );
    reject(
        &|a| {
            a["admissions"][0]["software_fixture"] = json!({"status": "unknown"});
        },
        SOFTWARE,
        "unknown_rights",
    );
    reject(
        &|a| {
            a["purpose"] = json!(PUBLIC);
        },
        PUBLIC,
        "denied_rights",
    );
    reject(
        &|a| {
            a["training"]["complete"] = json!(false);
        },
        SOFTWARE,
        "missing_training_coverage",
    );
    let lineage = &corpus["cases"][0]["lineage"];
    for field in [
        "source_id_sha256",
        "source_artifact_sha256",
        "content_sha256",
        "shingle_sha256",
    ] {
        reject(
            &|a| {
                a["training"]["rows"][0][field] = lineage[field].clone();
            },
            SOFTWARE,
            "training_overlap",
        );
    }
    assert_eq!(fs::read_dir(&scratch).unwrap().count(), 1);
}
