// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_benchmark_spec::{Digest, MAX_DOCUMENT_BYTES, Purpose, TrustedInputs, check};
use serde::Deserialize;
use serde::de::{MapAccess, Visitor, value::MapAccessDeserializer};
use sha2::{Digest as _, Sha256};
use std::collections::{BTreeMap, HashSet};
use std::ffi::OsStr;
use std::fs::{File, Metadata, read_dir, symlink_metadata};
use std::io::Read;
use std::path::{Component, Path, PathBuf};
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_CASES: usize = 1024;
const MAX_PAYLOAD_BYTES: usize = 128 * 1024;
const MAX_SCOPE_BYTES: usize = 512 * 1024;
const MAX_TIMESTAMP: u64 = 253_402_300_799;

type Result<T> = std::result::Result<T, &'static str>;

// Scope and payload objects reject positional JSON arrays, including nested records.
struct Object<T>(T);
impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: serde::Deserializer<'de>>(input: D) -> std::result::Result<Self, D::Error> {
        struct Named<T>(std::marker::PhantomData<T>);
        impl<'de, T: Deserialize<'de>> Visitor<'de> for Named<T> {
            type Value = Object<T>;

            fn expecting(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                out.write_str("a JSON object")
            }

            fn visit_map<A: MapAccess<'de>>(
                self,
                map: A,
            ) -> std::result::Result<Self::Value, A::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }
        input.deserialize_map(Named(std::marker::PhantomData))
    }
}

#[derive(Deserialize)]
enum ScopeVersion {
    #[serde(rename = "fdec-private-benchmark-scope/v1")]
    V1,
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Stage {
    Import,
    Annotations,
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum SourceKind {
    ConsentedModern,
    SoftwareFixture,
    Enron,
    Trec,
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case")]
enum Decision {
    Granted,
    Denied,
    Unknown,
    Revoked,
}

impl Decision {
    fn require(&self) -> Result<()> {
        match self {
            Self::Granted => Ok(()),
            Self::Denied => Err("denied_source_scope"),
            Self::Unknown => Err("unknown_source_scope"),
            Self::Revoked => Err("revoked_source_scope"),
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    #[serde(rename = "schema")]
    _schema: ScopeVersion,
    workspace: PathBuf,
    stage: Stage,
    purpose: Purpose,
    target_sha256: Digest,
    authority_sha256: Digest,
    corpus_sha256: Digest,
    source: SourceKind,
    source_id_sha256: Digest,
    source_artifact_sha256: Digest,
    source_decision: Decision,
    source_evidence_sha256: Option<Digest>,
    issued_at_unix_s: u64,
    expires_at_unix_s: u64,
    redaction_reviews: Vec<Object<Review>>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Review {
    case_id: String,
    payload_sha256: Digest,
    decision: Decision,
    evidence_sha256: Option<Digest>,
}

// Projection of the exact corpus bytes already validated by the v1 checker.
#[derive(Deserialize)]
struct Corpus {
    cohort: Cohort,
    cases: Vec<Case>,
}

#[derive(Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Cohort {
    Synthetic,
    ConsentedReal,
}

#[derive(Deserialize)]
struct Case {
    case_id: String,
    payload_sha256: Digest,
    lineage: Lineage,
}

#[derive(Deserialize)]
struct Lineage {
    source_id_sha256: Digest,
    source_artifact_sha256: Digest,
}

#[derive(Deserialize)]
enum PayloadVersion {
    #[serde(rename = "fdec-private-redacted-mail/v1")]
    V1,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RedactedPayload {
    #[serde(rename = "schema")]
    _schema: PayloadVersion,
    subject: String,
    body: String,
}

fn sha256(bytes: &[u8]) -> Digest {
    Digest::try_from(format!("{:x}", Sha256::digest(bytes))).expect("SHA-256 encoding")
}

fn parse_pin(value: &OsStr) -> Result<Digest> {
    Digest::try_from(value.to_str().ok_or("invalid_arguments")?.to_owned())
        .map_err(|_| "invalid_arguments")
}

fn now() -> Result<u64> {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|instant| instant.as_secs())
        .map_err(|_| "invalid_clock")
}

fn redirected(metadata: &Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x400;
        metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0
    }
    #[cfg(not(windows))]
    {
        metadata.file_type().is_symlink()
    }
}

fn check_path(path: &Path) -> Result<Metadata> {
    if !path.is_absolute() {
        return Err("unsafe_path");
    }
    for component in path.components() {
        match component {
            Component::RootDir => {}
            Component::Normal(name) => {
                let name = name.to_str().ok_or("unsafe_path")?;
                if name.contains(':') || name.ends_with(['.', ' ']) {
                    return Err("unsafe_path");
                }
            }
            #[cfg(windows)]
            Component::Prefix(prefix) if matches!(prefix.kind(), std::path::Prefix::Disk(_)) => {}
            _ => return Err("unsafe_path"),
        }
    }

    // This walks every ancestor so a junction or symlink cannot redirect a leaf.
    // The operator owns and holds the directory tree immutable during the check.
    for parent in path
        .ancestors()
        .skip(1)
        .filter(|path| path.has_root())
        .collect::<Vec<_>>()
        .into_iter()
        .rev()
    {
        let metadata = symlink_metadata(parent).map_err(|_| "unreadable_input")?;
        if redirected(&metadata) || !metadata.is_dir() {
            return Err("unsafe_path");
        }
    }
    let metadata = symlink_metadata(path).map_err(|_| "unreadable_input")?;
    if redirected(&metadata) {
        return Err("unsafe_path");
    }
    Ok(metadata)
}

fn read_file(path: &Path, limit: usize) -> Result<Vec<u8>> {
    let metadata = check_path(path)?;
    if !metadata.is_file() {
        return Err("unsafe_path");
    }
    if metadata.len() > limit as u64 {
        return Err("input_limit");
    }
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|file| file.take((limit + 1) as u64).read_to_end(&mut bytes))
        .map_err(|_| "unreadable_input")?;
    if bytes.len() > limit {
        return Err("input_limit");
    }
    Ok(bytes)
}

impl Scope {
    fn current(&self, time: u64) -> Result<()> {
        if self.issued_at_unix_s == 0
            || self.issued_at_unix_s >= self.expires_at_unix_s
            || self.expires_at_unix_s > MAX_TIMESTAMP
            || time < self.issued_at_unix_s
        {
            return Err("invalid_source_window");
        }
        if time >= self.expires_at_unix_s {
            return Err("expired_source_scope");
        }
        Ok(())
    }

    fn cohort(&self) -> Result<Cohort> {
        match (self.source, self.purpose) {
            (SourceKind::ConsentedModern, Purpose::PrivateEvaluation) => Ok(Cohort::ConsentedReal),
            (SourceKind::SoftwareFixture, Purpose::SoftwareFixture) => Ok(Cohort::Synthetic),
            (SourceKind::Enron | SourceKind::Trec, _) => Err("unsupported_source"),
            _ => Err("invalid_use_scope"),
        }
    }

    fn match_cases(&self, corpus: Corpus) -> Result<BTreeMap<String, Digest>> {
        if corpus.cohort != self.cohort()? {
            return Err("mixed_cohort");
        }
        if corpus.cases.len() > MAX_CASES || self.redaction_reviews.len() > MAX_CASES {
            return Err("input_limit");
        }
        let mut reviews = BTreeMap::new();
        for Object(review) in &self.redaction_reviews {
            if reviews.insert(review.case_id.as_str(), review).is_some() {
                return Err("invalid_redaction_review");
            }
        }
        let mut expected = BTreeMap::new();
        for case in corpus.cases {
            if case.lineage.source_id_sha256 != self.source_id_sha256
                || case.lineage.source_artifact_sha256 != self.source_artifact_sha256
            {
                return Err("unbound_source");
            }
            let review = reviews
                .remove(case.case_id.as_str())
                .ok_or("missing_redaction_review")?;
            if !matches!(review.decision, Decision::Granted)
                || review.evidence_sha256.is_none()
                || review.payload_sha256 != case.payload_sha256
            {
                return Err("invalid_redaction_review");
            }
            // The spec checker has already restricted every case ID to lowercase hex.
            expected.insert(format!("{}.json", case.case_id), case.payload_sha256);
        }
        if !reviews.is_empty() {
            return Err("invalid_redaction_review");
        }
        Ok(expected)
    }
}

fn validate_payload(bytes: &[u8]) -> Result<()> {
    let Object(payload): Object<RedactedPayload> =
        serde_json::from_slice(bytes).map_err(|_| "invalid_redacted_payload")?;
    // Enforce a plain-text transport. Semantic redaction remains a trusted review.
    let unsafe_text = |text: &str, multiline: bool| {
        text.chars()
            .any(|ch| ch.is_control() && !(multiline && matches!(ch, '\n' | '\t')))
    };
    if payload.subject.trim().is_empty() && payload.body.trim().is_empty()
        || unsafe_text(&payload.subject, false)
        || unsafe_text(&payload.body, true)
    {
        return Err("invalid_redacted_payload");
    }
    Ok(())
}

fn verify_payloads(root: &Path, expected: BTreeMap<String, Digest>) -> Result<()> {
    if !check_path(root)?.is_dir() {
        return Err("unsafe_path");
    }
    let mut present = HashSet::new();
    for entry in read_dir(root).map_err(|_| "unreadable_input")? {
        let entry = entry.map_err(|_| "unreadable_input")?;
        let name = entry
            .file_name()
            .into_string()
            .map_err(|_| "unexpected_payload")?;
        if !expected.contains_key(&name) {
            return Err("unexpected_payload");
        }
        let metadata = symlink_metadata(entry.path()).map_err(|_| "unreadable_input")?;
        if redirected(&metadata) || !metadata.is_file() {
            return Err("unsafe_path");
        }
        present.insert(name);
    }
    if present.len() != expected.len() {
        return Err("missing_payload");
    }
    for (name, pin) in expected {
        let bytes = read_file(&root.join(name), MAX_PAYLOAD_BYTES)?;
        if sha256(&bytes) != pin {
            return Err("payload_mismatch");
        }
        validate_payload(&bytes)?;
    }
    Ok(())
}

fn run() -> Result<&'static str> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let [
        stage,
        workspace,
        scope_path,
        scope_pin,
        authority_path,
        authority_pin,
        target_pin,
        purpose,
    ] = args.as_slice()
    else {
        return Err(if args.is_empty() {
            "insufficient_data"
        } else {
            "invalid_arguments"
        });
    };
    let stage = match stage.to_str() {
        Some("import") => Stage::Import,
        Some("annotations") => Stage::Annotations,
        _ => return Err("invalid_arguments"),
    };
    let workspace = Path::new(workspace);
    let scope_path = Path::new(scope_path);
    let scope_pin = parse_pin(scope_pin)?;
    let authority_pin = parse_pin(authority_pin)?;
    let target_pin = parse_pin(target_pin)?;
    let purpose = purpose
        .to_str()
        .and_then(Purpose::from_code)
        .ok_or("invalid_arguments")?;
    let scope_bytes = read_file(scope_path, MAX_SCOPE_BYTES)?;
    if sha256(&scope_bytes) != scope_pin {
        return Err("unbound_scope");
    }
    let Object(scope): Object<Scope> =
        serde_json::from_slice(&scope_bytes).map_err(|_| "malformed_scope")?;
    if scope.workspace != workspace
        || scope.stage != stage
        || scope.purpose != purpose
        || scope.authority_sha256 != authority_pin
        || scope.target_sha256 != target_pin
    {
        return Err("invalid_use_scope");
    }
    scope.cohort()?;
    scope.source_decision.require()?;
    if scope.source_evidence_sha256.is_none() {
        return Err("unknown_source_scope");
    }
    let start = now()?;
    scope.current(start)?;
    if !check_path(workspace)?.is_dir() {
        return Err("unsafe_path");
    }

    let corpus = read_file(&workspace.join("corpus.json"), MAX_DOCUMENT_BYTES)?;
    if sha256(&corpus) != scope.corpus_sha256 {
        return Err("unbound_corpus");
    }
    let authority_path = Path::new(authority_path);
    let authority = read_file(authority_path, MAX_DOCUMENT_BYTES)?;
    let admit = |time| {
        check(
            &corpus,
            &authority,
            TrustedInputs {
                authority_sha256: &authority_pin,
                target_sha256: &target_pin,
                purpose,
                now_unix_s: time,
            },
        )
        .map_err(|reason| reason.code())
    };
    admit(start)?;
    let projection = serde_json::from_slice(&corpus).map_err(|_| "malformed_corpus")?;
    let expected = scope.match_cases(projection)?;
    verify_payloads(&workspace.join("samples"), expected)?;

    // Recheck the protected inputs and the validity windows before reporting success.
    if sha256(&read_file(scope_path, MAX_SCOPE_BYTES)?) != scope_pin {
        return Err("unbound_scope");
    }
    if sha256(&read_file(authority_path, MAX_DOCUMENT_BYTES)?) != authority_pin {
        return Err("unbound_authority");
    }
    let finish = now()?;
    if finish < start {
        return Err("invalid_clock");
    }
    scope.current(finish)?;
    if finish != start {
        admit(finish)?;
    }
    Ok(match stage {
        Stage::Import => "import_verified",
        Stage::Annotations => "annotations_verified",
    })
}

fn main() -> ExitCode {
    match run() {
        Ok(status) => {
            println!("{status}");
            ExitCode::SUCCESS
        }
        Err(reason) => {
            eprintln!("{reason}");
            ExitCode::from(2)
        }
    }
}
