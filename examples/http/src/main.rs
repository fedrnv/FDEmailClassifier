// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    env,
    fs::File,
    io::{self, Read, Write},
    process::{Command, ExitCode, Stdio},
};

use fdemailclassifier_core::schema::{Classification, Status, Topic};
use serde::{Deserialize, Serialize};

const CURL: &str = if cfg!(windows) { "curl.exe" } else { "curl" };
const URL: &str = "http://127.0.0.1:18740/v1/classify";
const REQUEST_MAX: usize = 256 * 1024;
const RESPONSE_MAX: usize = 4096;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Email {
    subject: String,
    body: String,
    format: Format,
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
enum Format {
    Plain,
    Html,
}

#[derive(Serialize)]
struct Decision {
    status: Status,
    topics: Vec<Topic>,
}

fn read_bounded(source: impl Read, max: usize) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    source.take(max as u64 + 1).read_to_end(&mut bytes)?;
    if bytes.len() > max {
        return Err(io::Error::from(io::ErrorKind::InvalidData));
    }
    Ok(bytes)
}

fn validate_request(bytes: &[u8]) -> Result<Email, &'static str> {
    let invalid = "invalid request JSON";
    if bytes.iter().find(|byte| !byte.is_ascii_whitespace()) != Some(&b'{') {
        return Err(invalid);
    }
    let email: Email = serde_json::from_slice(bytes).map_err(|_| invalid)?;
    if email.subject.len() + email.body.len() > 16 * 1024
        || email.subject.chars().count() > 4096
        || email.body.trim().is_empty()
        || email.subject.contains('\0')
        || email.body.contains('\0')
    {
        return Err("invalid request fields");
    }
    Ok(email)
}

fn authorization(input: impl Read) -> Result<String, &'static str> {
    let invalid = "invalid bearer input";
    let bytes = read_bounded(input, 130).map_err(|_| invalid)?;
    let token = bytes
        .strip_suffix(b"\r\n")
        .or_else(|| bytes.strip_suffix(b"\n"))
        .unwrap_or(&bytes);
    if !(32..=128).contains(&token.len())
        || !token
            .iter()
            .all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'_'))
    {
        return Err(invalid);
    }
    String::from_utf8(token.to_vec()).map_err(|_| invalid)
}

fn load_decision(body: &[u8]) -> Result<Decision, &'static str> {
    let invalid = "invalid classification response";
    // Check object representation and use the shared typed decoder to reject
    // duplicate fields, unknown enum values and inconsistent classifications.
    let json: serde_json::Value = serde_json::from_slice(body).map_err(|_| invalid)?;
    if !json
        .get("security")
        .is_some_and(serde_json::Value::is_object)
    {
        return Err(invalid);
    }
    let result: Classification = serde_json::from_slice(body).map_err(|_| invalid)?;
    Ok(Decision {
        status: result.status,
        topics: result.topics,
    })
}

fn classify(email: &Email, token: &str) -> Result<Decision, String> {
    // Re-encode validated fields. JSON escapes control characters. Escape the
    // remaining config metacharacters so this is one literal data-binary value.
    let json = serde_json::to_string(email).map_err(|_| "could not encode request")?;
    let payload = json.replace('\\', "\\\\").replace('"', "\\\"");
    let config =
        format!("header = \"Authorization: Bearer {token}\"\ndata-binary = \"{payload}\"\n");
    let mut child = Command::new(CURL)
        .args([
            "-q",
            "--silent",
            "--noproxy",
            "*",
            "--proto",
            "=http",
            "--connect-timeout",
            "2",
            "--max-time",
            "10",
            "--max-filesize",
            "4096",
            "--header",
            "Content-Type: application/json",
            "--header",
            "Accept: application/json",
            "--write-out",
            "\n%{content_type}\n%{http_code}",
            "--config",
            "-",
            URL,
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "could not start curl")?;

    // Complete and close the config pipe before reading curl's response.
    let sent = child.stdin.take().unwrap().write_all(config.as_bytes());
    let captured =
        sent.and_then(|()| read_bounded(child.stdout.take().unwrap(), RESPONSE_MAX + 128));
    if captured.is_err() {
        let _ = child.kill();
    }
    let status = child.wait().map_err(|_| "could not wait for curl")?;
    let output = captured.map_err(|_| "could not capture bounded HTTP response")?;

    // Only the fixed-width numeric code can leave this error boundary.
    let mut fields = output.rsplitn(3, |byte| *byte == b'\n');
    let code = fields
        .next()
        .filter(|code| code.len() == 3 && code.iter().all(u8::is_ascii_digit) && *code != b"000");
    let Some(code) = code else {
        return Err("loopback HTTP request failed".into());
    };
    if code != b"200" {
        return Err(format!(
            "classification failed (HTTP {})",
            String::from_utf8_lossy(code)
        ));
    }
    if !status.success() {
        return Err("could not read bounded classification response".into());
    }
    let (Some(media), Some(body)) = (fields.next(), fields.next()) else {
        return Err("invalid classification response framing".into());
    };
    if !media.eq_ignore_ascii_case(b"application/json") {
        return Err("invalid classification response media type".into());
    }
    if body.len() > RESPONSE_MAX {
        return Err("classification response exceeds size limit".into());
    }
    load_decision(body).map_err(String::from)
}

fn run() -> Result<(), String> {
    let mut args = env::args_os().skip(1);
    let path = args
        .next()
        .filter(|_| args.next().is_none())
        .ok_or("usage: fdemailclassifier-http-example <request.json> (bearer supplied on stdin)")?;
    let file = File::open(path).map_err(|_| "could not open request file")?;
    let body =
        read_bounded(file, REQUEST_MAX).map_err(|_| "could not read bounded request file")?;
    let email = validate_request(&body)?;
    let token = authorization(io::stdin().lock())?;
    let result = classify(&email, &token)?;
    let output = serde_json::to_string(&result).map_err(|_| "could not encode decision")?;
    writeln!(io::stdout().lock(), "{output}").map_err(|_| "could not write decision")?;
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            let _ = writeln!(io::stderr().lock(), "{message}");
            ExitCode::FAILURE
        }
    }
}
