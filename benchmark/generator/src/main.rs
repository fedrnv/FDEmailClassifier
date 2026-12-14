// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_benchmark_spec::{Digest, MAX_DOCUMENT_BYTES, Purpose, TrustedInputs, check};
use serde::Deserialize;
use sha2::{Digest as _, Sha256};
use std::collections::BTreeMap;
use std::ffi::{OsStr, OsString};
use std::fs::{File, Metadata, read_dir, symlink_metadata};
use std::io::{self, Read};
use std::path::Path;
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Deserialize)]
struct Pack {
    cases: Vec<Sample>,
}

#[derive(Deserialize)]
struct Sample {
    case_id: String,
    payload_sha256: Digest,
}

fn read_metadata(path: &OsStr) -> Result<Vec<u8>, &'static str> {
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|file| {
            file.take((MAX_DOCUMENT_BYTES + 1) as u64)
                .read_to_end(&mut bytes)
        })
        .map_err(|_| "unreadable_input")?;
    if bytes.len() > MAX_DOCUMENT_BYTES {
        return Err("input_limit");
    }
    Ok(bytes)
}

fn pin(value: &OsStr) -> Result<Digest, &'static str> {
    Digest::try_from(value.to_str().ok_or("unbound_authority")?.to_owned())
        .map_err(|_| "unbound_authority")
}

fn is_link(metadata: &Metadata) -> bool {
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

fn verify_samples(corpus: &[u8], directory: &Path) -> Result<(), &'static str> {
    // These are the same in-memory bytes already admitted by the v1 checker.
    // Its checked case IDs are lowercase SHA-256 strings, never supplied paths.
    let pack: Pack = serde_json::from_slice(corpus).map_err(|_| "malformed_corpus")?;
    let root = symlink_metadata(directory).map_err(|_| "unreadable_payload")?;
    if !root.is_dir() || is_link(&root) {
        return Err("unreadable_payload");
    }
    let expected: BTreeMap<_, _> = pack
        .cases
        .into_iter()
        .map(|sample| {
            (
                OsString::from(format!("{}.json", sample.case_id)),
                sample.payload_sha256,
            )
        })
        .collect();
    let entries = read_dir(directory).map_err(|_| "unreadable_payload")?;
    for entry in entries {
        let name = entry.map_err(|_| "unreadable_payload")?.file_name();
        if !expected.contains_key(&name) {
            return Err("unexpected_payload");
        }
    }
    for (name, expected_digest) in expected {
        let path = directory.join(name);
        let metadata = symlink_metadata(&path).map_err(|_| "unreadable_payload")?;
        if !metadata.is_file() || is_link(&metadata) {
            return Err("unreadable_payload");
        }
        let file = File::open(path).map_err(|_| "unreadable_payload")?;
        let mut digest = Sha256::new();
        let size = io::copy(&mut file.take((MAX_DOCUMENT_BYTES + 1) as u64), &mut digest)
            .map_err(|_| "unreadable_payload")?;
        if size > MAX_DOCUMENT_BYTES as u64 {
            return Err("input_limit");
        }
        let observed =
            Digest::try_from(format!("{:x}", digest.finalize())).expect("SHA-256 encoding");
        if observed != expected_digest {
            return Err("payload_mismatch");
        }
    }
    Ok(())
}

fn run() -> Result<&'static str, &'static str> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let [
        corpus,
        authority,
        authority_pin,
        target_pin,
        purpose,
        optional @ ..,
    ] = args.as_slice()
    else {
        return Err("invalid_admission");
    };
    let sample_directory = match optional {
        [] => None,
        [directory] => Some(Path::new(directory)),
        _ => return Err("invalid_admission"),
    };
    let authority_pin = pin(authority_pin)?;
    let target_pin = pin(target_pin)?;
    let purpose = purpose
        .to_str()
        .and_then(Purpose::from_code)
        .filter(|purpose| *purpose != Purpose::PrivateEvaluation)
        .ok_or("invalid_admission")?;
    let now_unix_s = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|_| "invalid_consent")?
        .as_secs();

    let corpus = read_metadata(corpus)?;
    check(
        &corpus,
        &read_metadata(authority)?,
        TrustedInputs {
            authority_sha256: &authority_pin,
            target_sha256: &target_pin,
            purpose,
            now_unix_s,
        },
    )
    .map_err(|reason| reason.code())?;

    if let Some(directory) = sample_directory {
        verify_samples(&corpus, directory)?;
        return Ok("payloads_verified");
    }
    Ok("metadata_accepted")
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
