//! Non-shipped aggregate-only diagnostic. It grants no inference authority.
use fdemailclassifier_core::classifier::security::{SecurityCalibration, SecurityHead, Specialist};
use fdemailclassifier_core::schema::calibration::Decision;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};

const ROOT: &str = "/root/fdec273-security-v2-20261205";
const CACHE: &str = "/root/fdec265-full-smoke-20261205/cache";
const SPAM: &str = "8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71";
const PHISHING: &str = "3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8";
const SPAM_CAL: &str = "f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3";
const PHISHING_CAL: &str = "0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f";
const COUNT: usize = 16;
const DIMENSION: usize = 1024;

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn read_private(path: &Path) -> Vec<u8> {
    use std::os::unix::fs::{MetadataExt, PermissionsExt};
    let meta = fs::symlink_metadata(path).expect("private file metadata");
    assert!(meta.is_file() && meta.uid() == 0 && meta.permissions().mode() & 0o077 == 0);
    fs::read(path).expect("private file read")
}

fn component(hash: &str, extension: &str) -> Vec<u8> {
    let bytes = read_private(&Path::new(CACHE).join(format!("{hash}.{extension}")));
    assert_eq!(digest(&bytes), hash, "component identity mismatch");
    bytes
}

fn vectors(name: &str) -> Vec<Vec<f32>> {
    let root = Path::new(ROOT);
    let report: Value =
        serde_json::from_slice(&read_private(&root.join(format!("encoder-{name}.json"))))
            .expect("encoder report");
    assert_eq!(report["format"], name);
    assert_eq!(report["inputs"], COUNT);
    assert_eq!(report["dimension"], DIMENSION);
    assert_eq!(report["real_mail"], false);
    assert_eq!(report["production_guard_executed"], false);
    for key in ["oom", "oom_kill", "max"] {
        assert_eq!(report["memory_events"][key], 0);
    }
    let bytes = read_private(&root.join(format!("features-{name}.bin")));
    assert_eq!(
        Some(digest(&bytes).as_str()),
        report["features_sha256"].as_str()
    );
    assert_eq!(bytes.len(), 16 + COUNT * DIMENSION * 4);
    assert_eq!(&bytes[..8], b"FDSEC01\0");
    assert_eq!(
        u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize,
        COUNT
    );
    assert_eq!(
        u32::from_le_bytes(bytes[12..16].try_into().unwrap()) as usize,
        DIMENSION
    );
    bytes[16..]
        .as_chunks::<{ DIMENSION * 4 }>()
        .0
        .iter()
        .map(|vector| {
            let values: Vec<_> = vector
                .as_chunks::<4>()
                .0
                .iter()
                .map(|x| f32::from_le_bytes(*x))
                .collect();
            assert!(values.iter().all(|x| x.is_finite()));
            values
        })
        .collect()
}

fn counts(values: &[Decision]) -> Value {
    let clear = values.iter().filter(|x| **x == Decision::Clear).count();
    let flagged = values.iter().filter(|x| **x == Decision::Flagged).count();
    json!({"clear": clear, "flagged": flagged, "abstained": values.len() - clear - flagged})
}

fn main() {
    let root = PathBuf::from(ROOT);
    let spam = SecurityHead::from_safetensors(&component(SPAM, "safetensors"), SPAM).unwrap();
    let phishing =
        SecurityHead::from_safetensors(&component(PHISHING, "safetensors"), PHISHING).unwrap();
    let spam_cal = SecurityCalibration::from_json(
        &component(SPAM_CAL, "json"),
        SPAM_CAL,
        &spam,
        Specialist::Spam,
        "und",
    )
    .unwrap();
    let phishing_cal = SecurityCalibration::from_json(
        &component(PHISHING_CAL, "json"),
        PHISHING_CAL,
        &phishing,
        Specialist::Phishing,
        "und",
    )
    .unwrap();
    let models = [
        ("F16", vectors("F16")),
        ("Q8", vectors("Q8")),
        ("Q4", vectors("Q4")),
    ];
    let decisions: Vec<_> = models
        .iter()
        .map(|(_, rows)| {
            let spam_decisions: Vec<_> = rows
                .iter()
                .map(|x| spam_cal.decide("und", Some(&spam.score(x).unwrap())))
                .collect();
            let phishing_decisions: Vec<_> = rows
                .iter()
                .map(|x| phishing_cal.decide("und", Some(&phishing.score(x).unwrap())))
                .collect();
            (spam_decisions, phishing_decisions)
        })
        .collect();
    let mut variants = serde_json::Map::new();
    for index in 0..models.len() {
        let (name, rows) = &models[index];
        let mut cosines = Vec::new();
        let mut errors = Vec::new();
        for (reference, candidate) in models[0].1.iter().zip(rows) {
            let mut dot = 0.0_f64;
            let mut a = 0.0_f64;
            let mut b = 0.0_f64;
            let mut delta = 0.0_f64;
            for (&x, &y) in reference.iter().zip(candidate) {
                let (x, y) = (f64::from(x), f64::from(y));
                dot += x * y;
                a += x * x;
                b += y * y;
                delta += (x - y) * (x - y);
            }
            assert!(a > 0.0 && b > 0.0);
            let cosine = dot / (a.sqrt() * b.sqrt());
            let relative = delta.sqrt() / a.sqrt();
            assert!(cosine.is_finite() && relative.is_finite());
            cosines.push(cosine);
            errors.push(relative);
        }
        let agree = |head: usize| {
            let reference = if head == 0 {
                &decisions[0].0
            } else {
                &decisions[0].1
            };
            let candidate = if head == 0 {
                &decisions[index].0
            } else {
                &decisions[index].1
            };
            reference
                .iter()
                .zip(candidate)
                .filter(|(a, b)| a == b)
                .count()
        };
        variants.insert((*name).to_owned(), json!({
            "mean_cosine": cosines.iter().sum::<f64>() / COUNT as f64,
            "min_cosine": cosines.iter().copied().fold(f64::INFINITY, f64::min),
            "mean_relative_l2": errors.iter().sum::<f64>() / COUNT as f64,
            "max_relative_l2": errors.iter().copied().fold(0.0_f64, f64::max),
            "spam": {"counts": counts(&decisions[index].0), "exact_agreement_with_f16": agree(0)},
            "phishing": {"counts": counts(&decisions[index].1), "exact_agreement_with_f16": agree(1)}
        }));
    }
    let result = json!({"schema":"fdec273-security-comparison/v1", "inputs":COUNT,
        "dimension":DIMENSION, "real_mail":false, "production_guard_executed":false,
        "accuracy_claimed":false, "variants":variants});
    // Re-read and authenticate the exact source components after scoring.
    for (hash, extension) in [
        (SPAM, "safetensors"),
        (PHISHING, "safetensors"),
        (SPAM_CAL, "json"),
        (PHISHING_CAL, "json"),
    ] {
        let _ = component(hash, extension);
    }
    let path = root.join("security-aggregate-v2.json");
    let mut out = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)
        .unwrap();
    serde_json::to_writer(&mut out, &result).unwrap();
    out.write_all(b"\n").unwrap();
    println!("Verified components and wrote aggregate-only comparison.");
}
