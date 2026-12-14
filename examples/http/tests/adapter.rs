// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    io::Write,
    path::Path,
    process::{Command, Output, Stdio},
    sync::atomic::{AtomicUsize, Ordering},
    time::Duration,
};

use axum::{Router, body::Bytes, http::HeaderMap, routing::post};
use serde_json::Value;
use tokio::net::{TcpListener, TcpStream};

const ADDRESS: &str = "127.0.0.1:18740";
const TOKEN: &str = "synthetic-adapter-token-only-012345";
const WRONG_TOKEN: &str = "synthetic-rejected-token-only-0123";
const CHALLENGE: &str = "fixture-header-sensitive-marker";
const REQUEST: &str = include_str!("../synthetic-email.json");
const CLASSIFIED: &str = include_str!("../../../schemas/examples/classified.json");
const ABSTAINED: &str = include_str!("../../../schemas/examples/abstained.json");

async fn fixture(
    headers: HeaderMap,
    body: Bytes,
    call: usize,
) -> impl axum::response::IntoResponse {
    let expected_token = if call == 2 { WRONG_TOKEN } else { TOKEN };
    let expected_auth = format!("Bearer {expected_token}");
    assert!(
        headers
            .get("authorization")
            .is_some_and(|value| value == expected_auth.as_str())
    );
    assert!(
        headers
            .get("content-type")
            .is_some_and(|value| value == "application/json")
    );
    assert!(headers.get("x-unexpected").is_none());
    assert_eq!(headers.get_all("authorization").iter().count(), 1);
    let expected = serde_json::from_str::<Value>(REQUEST).unwrap();
    assert!(serde_json::from_slice::<Value>(&body).is_ok_and(|value| value == expected));

    let (status, media, reply) = match call {
        0 => (200, "application/json", CLASSIFIED.to_owned()),
        1 => (200, "application/json", ABSTAINED.to_owned()),
        2 => (
            401,
            "application/json",
            format!("error body reports {WRONG_TOKEN}"),
        ),
        3 => (307, "application/json", CHALLENGE.to_owned()),
        4 => (
            200,
            "application/json",
            format!("invalid JSON with {TOKEN}"),
        ),
        5 => (
            200,
            "application/json",
            CLASSIFIED.replacen("\"1\"", "\"1\",\"schema_version\":\"1\"", 1),
        ),
        6 => (200, "text/plain", CLASSIFIED.to_owned()),
        7 => (200, "application/json", " ".repeat(4097)),
        _ => panic!("unexpected adapter request"),
    };
    (
        axum::http::StatusCode::from_u16(status).unwrap(),
        [
            ("content-type", media),
            ("www-authenticate", CHALLENGE),
            ("location", "http://127.0.0.1:18740/v1/classify"),
        ],
        reply,
    )
}

async fn cli(name: &str, token: &str) -> Output {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join(name);
    let stdin = format!("{token}\r\n");
    tokio::task::spawn_blocking(move || {
        let mut child = Command::new(env!("CARGO_BIN_EXE_fdemailclassifier-http-example"))
            .arg(path)
            .env("http_proxy", "http://127.0.0.1:1")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .expect("start adapter");
        let _ = child.stdin.take().unwrap().write_all(stdin.as_bytes());
        child.wait_with_output().expect("wait for adapter")
    })
    .await
    .expect("join adapter process")
}

fn succeeded(output: Output, expected: &[u8]) {
    assert!(output.status.success(), "adapter should succeed");
    assert!(
        output.stdout == expected,
        "adapter should print only the decision"
    );
    assert!(
        output.stderr.is_empty(),
        "success should have no diagnostics"
    );
}

fn rejected(output: Output, expected: &[u8]) {
    assert!(!output.status.success(), "adapter should fail");
    assert!(output.stdout.is_empty(), "failure must have no decision");
    assert!(
        output.stderr == expected,
        "failure must have only the redacted diagnostic"
    );
}

#[test]
fn advisory_cli_with_synthetic_and_standalone_services() {
    tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .unwrap()
        .block_on(async {
            let listener = TcpListener::bind(ADDRESS)
                .await
                .expect("test owns the loopback port");
            let calls = std::sync::Arc::new(AtomicUsize::new(0));
            let counter = calls.clone();
            let app = Router::new().route(
                "/v1/classify",
                post(move |headers, body| {
                    let call = counter.fetch_add(1, Ordering::SeqCst);
                    fixture(headers, body, call)
                }),
            );
            let server = tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });

            rejected(cli("Cargo.toml", TOKEN).await, b"invalid request JSON\n");
            rejected(
                cli("synthetic-email.json", "bad-token\nurl = unusable").await,
                b"invalid bearer input\n",
            );
            assert_eq!(calls.load(Ordering::SeqCst), 0);
            succeeded(
                cli("synthetic-email.json", TOKEN).await,
                b"{\"status\":\"classified\",\"topics\":[\"work\",\"finance\"]}\n",
            );
            succeeded(
                cli("synthetic-email.json", TOKEN).await,
                b"{\"status\":\"abstained\",\"topics\":[]}\n",
            );
            rejected(
                cli("synthetic-email.json", WRONG_TOKEN).await,
                b"classification failed (HTTP 401)\n",
            );
            for diagnostic in [
                &b"classification failed (HTTP 307)\n"[..],
                b"invalid classification response\n",
                b"invalid classification response\n",
                b"invalid classification response media type\n",
                b"could not read bounded classification response\n",
            ] {
                rejected(cli("synthetic-email.json", TOKEN).await, diagnostic);
            }
            assert_eq!(calls.load(Ordering::SeqCst), 8);
            server.abort();
            assert!(server.await.unwrap_err().is_cancelled());

            let standalone = tokio::spawn(fdemailclassifier_server::serve(
                ADDRESS.parse().unwrap(),
                None,
            ));
            tokio::time::timeout(Duration::from_secs(2), async {
                loop {
                    assert!(!standalone.is_finished(), "standalone bind must succeed");
                    if TcpStream::connect(ADDRESS).await.is_ok() {
                        break;
                    }
                    tokio::time::sleep(Duration::from_millis(10)).await;
                }
            })
            .await
            .expect("standalone listener readiness");
            rejected(
                cli("synthetic-email.json", TOKEN).await,
                b"classification failed (HTTP 503)\n",
            );
            standalone.abort();
            assert!(standalone.await.unwrap_err().is_cancelled());
        });
}
