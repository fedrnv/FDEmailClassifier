// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_benchmark_spec::{
    Digest, MAX_DOCUMENT_BYTES, Purpose, Rejection, TrustedInputs, check,
};
use std::ffi::OsStr;
use std::fs::File;
use std::io::Read;
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

fn read_file(path: &OsStr) -> Result<Vec<u8>, Rejection> {
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|file| {
            file.take((MAX_DOCUMENT_BYTES + 1) as u64)
                .read_to_end(&mut bytes)
        })
        .map_err(|_| Rejection::UnreadableInput)?;
    if bytes.len() > MAX_DOCUMENT_BYTES {
        return Err(Rejection::InputLimit);
    }
    Ok(bytes)
}

fn pin(value: &OsStr) -> Result<Digest, Rejection> {
    Digest::try_from(
        value
            .to_str()
            .ok_or(Rejection::UnboundAuthority)?
            .to_owned(),
    )
    .map_err(|_| Rejection::UnboundAuthority)
}

fn run() -> Result<(), Rejection> {
    let arguments: Vec<_> = std::env::args_os().skip(1).collect();
    let [
        corpus_file,
        authority_file,
        authority_pin,
        target_pin,
        purpose,
    ] = arguments.as_slice()
    else {
        return Err(Rejection::InvalidAdmission);
    };
    let authority_pin = pin(authority_pin)?;
    let target_pin = pin(target_pin)?;
    let purpose = purpose
        .to_str()
        .and_then(Purpose::from_code)
        .ok_or(Rejection::InvalidAdmission)?;
    let now_unix_s = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|_| Rejection::InvalidConsent)?
        .as_secs();

    check(
        &read_file(corpus_file)?,
        &read_file(authority_file)?,
        TrustedInputs {
            authority_sha256: &authority_pin,
            target_sha256: &target_pin,
            purpose,
            now_unix_s,
        },
    )
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => {
            println!("accepted");
            ExitCode::SUCCESS
        }
        Err(reason) => {
            eprintln!("{}", reason.code());
            ExitCode::from(2)
        }
    }
}
