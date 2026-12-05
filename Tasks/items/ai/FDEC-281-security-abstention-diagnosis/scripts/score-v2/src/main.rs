//! Private aggregate-only diagnosis; no production authorization is implied.
use fdemailclassifier_core::classifier::security::{SecurityCalibration, SecurityHead, Specialist};
use fdemailclassifier_core::schema::calibration::{Abstention, Decision};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt};
use std::path::Path;

const ROOT: &str = "/root/fdec281-security-20261205";
const OLD: &str = "/root/fdec280-full-v4-20261205";
const CACHE: &str = "/root/fdec265-full-smoke-20261205/cache";
const SPAM: &str = "8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71";
const PHISHING: &str = "3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8";
const SPAM_CAL: &str = "f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3";
const PHISHING_CAL: &str = "0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f";
const COUNT: usize = 24;
const DIMENSION: usize = 1024;

fn digest(data: &[u8]) -> String { format!("{:x}", Sha256::digest(data)) }
fn read(path: &Path) -> Vec<u8> {
    let m = fs::symlink_metadata(path).expect("private metadata");
    assert!(m.is_file() && m.uid() == 0 && m.permissions().mode() & 0o077 == 0);
    fs::read(path).expect("private read")
}
fn value(path: &Path) -> Value { serde_json::from_slice(&read(path)).expect("private JSON") }
fn component(hash: &str, extension: &str) -> Vec<u8> {
    let bytes = read(&Path::new(CACHE).join(format!("{hash}.{extension}")));
    assert!(digest(&bytes) == hash, "component mismatch");
    bytes
}
fn reason(decision: Decision) -> &'static str {
    match decision {
        Decision::Clear => "clear", Decision::Flagged => "flagged",
        Decision::Abstained(Abstention::Unsupported) => "unsupported",
        Decision::Abstained(Abstention::Unmeasured) => "unmeasured",
        Decision::Abstained(Abstention::OutsideValidationRange) => "outside_validation_range",
        Decision::Abstained(Abstention::UncertainBand) => "uncertain_band",
    }
}
fn wire(decision: Decision) -> &'static str {
    match decision { Decision::Clear => "clear", Decision::Flagged => "flagged", Decision::Abstained(_) => "unknown" }
}
fn main() {
    let root=Path::new(ROOT); let old=Path::new(OLD);
    for path in [Path::new("/root"),root,&root.join("cases"),old,&old.join("cases")] {
        let m=fs::symlink_metadata(path).expect("private directory");
        assert!(m.is_dir() && m.uid()==0 && m.permissions().mode() & 0o777==0o700 && path.canonicalize().unwrap()==path);
    }
    let before=value(&root.join("verified-before.json"));
    assert!(before["phase"]=="complete" && before["stage"]=="before", "invalid verification");
    let corpus=value(&old.join("corpus.json"));
    assert!(digest(&read(&old.join("corpus.json"))) == before["corpus_sha256"].as_str().unwrap(), "corpus mismatch");
    let rows=corpus["rows"].as_array().expect("rows"); assert_eq!(rows.len(),COUNT);
    let spam=SecurityHead::from_safetensors(&component(SPAM,"safetensors"),SPAM).unwrap();
    let phishing=SecurityHead::from_safetensors(&component(PHISHING,"safetensors"),PHISHING).unwrap();
    let spam_cal=SecurityCalibration::from_json(&component(SPAM_CAL,"json"),SPAM_CAL,&spam,Specialist::Spam,"und").unwrap();
    let phishing_cal=SecurityCalibration::from_json(&component(PHISHING_CAL,"json"),PHISHING_CAL,&phishing,Specialist::Phishing,"und").unwrap();
    let mut formats=serde_json::Map::new();
    for fmt in ["F16","Q8","Q4"] {
        let report=value(&root.join(format!("encoder-{fmt}.json")));
        assert!(report["format"]==fmt && report["inputs"]==COUNT, "report identity mismatch");
        assert!(report["real_mail"]==false && report["production_guard_executed"]==false, "report scope mismatch");
        assert!(report["corpus_sha256"] == before["corpus_sha256"], "corpus binding mismatch");
        assert!(report["binary_corpus_sha256"] == before["binary_corpus_sha256"], "binary corpus binding mismatch");
        for key in ["oom","oom_kill","max"] { assert!(report["memory_events"][key]==0, "resource event"); }
        let data=read(&root.join(format!("features-{fmt}.bin")));
        assert!(digest(&data) == report["features_sha256"].as_str().unwrap(), "feature identity mismatch");
        assert!(data.len()==16+COUNT*DIMENSION*4 && &data[..8]==b"FDSEC01\0", "feature file invalid");
        assert_eq!(u32::from_le_bytes(data[8..12].try_into().unwrap()) as usize,COUNT);
        assert_eq!(u32::from_le_bytes(data[12..16].try_into().unwrap()) as usize,DIMENSION);
        let case_path=old.join("cases").join(format!("{fmt}.json"));
        assert!(digest(&read(&case_path)) == before["case_sha256"][fmt].as_str().unwrap(), "case identity mismatch");
        let case=value(&case_path); let observations=case["observations"].as_array().unwrap();
        assert_eq!(observations.len(),COUNT);
        let mut counts: BTreeMap<String,BTreeMap<String,BTreeMap<String,u64>>> = BTreeMap::new();
        let mut mismatches: BTreeMap<String,BTreeMap<String,u64>> = BTreeMap::new();
        for group in ["phishing","spam","ordinary"] {
            let mut heads=BTreeMap::new(); let mut mm=BTreeMap::new();
            for h in ["spam","phishing"] {
                heads.insert(h.to_string(),["clear","flagged","unsupported","unmeasured","outside_validation_range","uncertain_band"].into_iter().map(|x|(x.to_string(),0)).collect());
                mm.insert(h.to_string(),0);
            }
            counts.insert(group.to_string(),heads); mismatches.insert(group.to_string(),mm);
        }
        for (i,chunk) in data[16..].chunks_exact(DIMENSION*4).enumerate() {
            let features: Vec<f32>=chunk.chunks_exact(4).map(|x|f32::from_le_bytes(x.try_into().unwrap())).collect();
            assert!(features.iter().all(|x|x.is_finite()));
            let group=rows[i]["group"].as_str().unwrap();
            assert_eq!(rows[i]["index"],i); assert_eq!(observations[i]["index"],i);
            assert!(observations[i]["group"] == group, "group mismatch"); assert!(observations[i]["outcome"]=="schema_valid", "invalid observation");
            let decisions=[("spam",spam_cal.decide("und",Some(&spam.score(&features).unwrap()))),
                           ("phishing",phishing_cal.decide("und",Some(&phishing.score(&features).unwrap())))];
            for (head,decision) in decisions {
                *counts.get_mut(group).unwrap().get_mut(head).unwrap().get_mut(reason(decision)).unwrap()+=1;
                if observations[i]["result"]["security"][head]!=wire(decision) {
                    *mismatches.get_mut(group).unwrap().get_mut(head).unwrap()+=1;
                }
            }
        }
        formats.insert(fmt.to_string(),json!({"counts":counts,"mismatches":mismatches,"inputs":COUNT}));
    }
    let output=json!({"phase":"complete","formats":formats,"real_mail":false,"production_guard_executed":false});
    let path=root.join("reason-aggregate.json");
    let mut file=OpenOptions::new().write(true).create_new(true).mode(0o600).open(path).unwrap();
    writeln!(file,"{}",output).unwrap();
    println!("Private aggregate completed; individual data retained privately.");
}
