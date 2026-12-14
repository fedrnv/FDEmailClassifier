// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    io::{Read, Write},
    net::TcpStream,
    sync::atomic::{AtomicBool, AtomicUsize, Ordering},
    time::Duration,
};

use fdemailclassifier_core::{
    runtime::selected::synthetic::{SyntheticSelectedSession, session},
    sdk_v1::Settings,
};
use serde_json::{Value, json};

use super::*;

pub(super) struct Fixture {
    session: SyntheticSelectedSession,
    submissions: Arc<AtomicUsize>,
    publish_allowed: Arc<AtomicBool>,
}

impl Fixture {
    pub(super) fn publication_check(&self) -> PublicationCheck {
        let allowed = self.publish_allowed.clone();
        Box::new(move || allowed.load(Ordering::Relaxed))
    }

    pub(super) async fn classify(&self, email: PreparedEmail) -> Result<Classification, SdkError> {
        if email.subject() != "Synthetic subject" || email.body() != "Synthetic body" {
            return Err(SdkError::InputRejected);
        }
        self.submissions.fetch_add(1, Ordering::Relaxed);
        let request = self.session.submit(Settings::new(1).unwrap())?;
        tokio::task::spawn_blocking(move || request.wait_classification())
            .await
            .map_err(|_| SdkError::ClassificationFailed)?
    }
}

fn run(test: impl std::future::Future<Output = ()>) {
    tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .unwrap()
        .block_on(test);
}

async fn listener(backend: Option<Backend>) -> SocketAddr {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move { axum::serve(listener, routes(backend)).await.unwrap() });
    addr
}

struct Reply {
    status: u16,
    headers: String,
    body: Value,
}

impl Reply {
    fn error(self, status: u16, error: &str) {
        assert_eq!(self.status, status);
        assert_eq!(self.body, json!({"error": error}));
    }
}

async fn exchange(addr: SocketAddr, request: String) -> Reply {
    tokio::task::spawn_blocking(move || {
        let timeout = Duration::from_secs(10);
        let mut connection = TcpStream::connect_timeout(&addr, timeout).unwrap();
        connection.set_read_timeout(Some(timeout)).unwrap();
        connection.set_write_timeout(Some(timeout)).unwrap();
        connection.write_all(request.as_bytes()).unwrap();
        let mut wire = String::new();
        connection.read_to_string(&mut wire).unwrap();
        let (headers, body) = wire.split_once("\r\n\r\n").unwrap();
        let status = headers.split_whitespace().nth(1).unwrap().parse().unwrap();
        Reply {
            status,
            headers: headers.to_owned(),
            body: serde_json::from_str(body).unwrap(),
        }
    })
    .await
    .unwrap()
}

async fn request(
    addr: SocketAddr,
    method: &str,
    path: &str,
    content_type: &str,
    body: &str,
) -> Reply {
    exchange(
        addr,
        format!(
            "{method} {path} HTTP/1.1\r\nHost: {addr}\r\nConnection: close\r\nContent-Type: {content_type}\r\nContent-Length: {}\r\n\r\n{body}",
            body.len()
        ),
    )
    .await
}

async fn post_json(addr: SocketAddr, path: &str, body: &Value) -> Reply {
    request(addr, "POST", path, "application/json", &body.to_string()).await
}

const SINGLE: &str = "/v1/classify";
const BATCH: &str = "/v1/classify/batch";

fn email() -> Value {
    json!({"subject": "Synthetic subject", "body": "Synthetic body", "format": "plain"})
}

#[test]
fn metadata_routes_and_local_boundary() {
    run(async {
        let addr = listener(None).await;
        let health = request(addr, "GET", "/health", "application/json", "").await;
        assert_eq!(health.status, 200);
        assert!(health.headers.contains("cache-control: no-store"));
        assert_eq!(health.body, json!({"status":"ok"}));
        let version = request(addr, "GET", "/version", "application/json", "").await;
        assert_eq!(version.status, 200);
        assert_eq!(
            version.body,
            json!({"api_version": "1", "service_version": env!("CARGO_PKG_VERSION")})
        );

        request(addr, "GET", "/unknown", "application/json", "")
            .await
            .error(404, "not_found");
        let wrong_method = request(addr, "GET", SINGLE, "application/json", "").await;
        assert!(wrong_method.headers.contains("allow: POST"));
        wrong_method.error(405, "method_not_allowed");
        exchange(
            addr,
            "GET /health HTTP/1.1\r\nHost: invalid.example\r\nConnection: close\r\n\r\n".to_owned(),
        )
        .await
        .error(400, "invalid_host");
        exchange(addr, format!("GET http://invalid.example/health HTTP/1.1\r\nHost: {addr}\r\nConnection: close\r\n\r\n"))
            .await.error(400, "invalid_host");

        for address in ["0.0.0.0:0", "[::]:0", "192.0.2.1:0"] {
            assert_eq!(
                serve(address.parse().unwrap(), None)
                    .await
                    .unwrap_err()
                    .kind(),
                io::ErrorKind::InvalidInput
            );
        }
        assert!(ensure_loopback("[::1]:8000".parse().unwrap()).is_ok());

        post_json(addr, SINGLE, &email())
            .await
            .error(503, "classification_unavailable");
        post_json(addr, BATCH, &json!({"emails": [email()]}))
            .await
            .error(503, "classification_unavailable");
        post_json(addr, SINGLE, &json!({}))
            .await
            .error(400, "invalid_json");
    });
}

#[test]
fn validates_full_requests_and_recovers_with_the_real_synthetic_worker() {
    run(async {
        let worker = session(false).unwrap();
        let expected = worker
            .submit(Settings::new(1).unwrap())
            .unwrap()
            .wait_classification()
            .unwrap();
        let expected_json = serde_json::to_value(expected).unwrap();
        let submissions = Arc::new(AtomicUsize::new(0));
        let publish_allowed = Arc::new(AtomicBool::new(true));
        let addr = listener(Some(Backend::Synthetic(Fixture {
            session: worker,
            submissions: submissions.clone(),
            publish_allowed: publish_allowed.clone(),
        })))
        .await;

        for input in [
            "",
            "{",
            r#"{"subject":"Synthetic subject","body":"Synthetic body"}"#,
            r#"{"subject":"s","body":"b","format":"plain","model_path":"synthetic"}"#,
            r#"{"subject":"s","body":"b","body":"duplicate","format":"plain"}"#,
            r#"{"subject":"s","body":"b","format":"mime"}"#,
            r#"["Synthetic subject","Synthetic body","plain"]"#,
            r#"{"subject":"s","body":"b","format":"plain"} true"#,
        ] {
            request(addr, "POST", SINGLE, "application/json", input)
                .await
                .error(400, "invalid_json");
        }
        request(addr, "POST", SINGLE, "text/plain", "{}")
            .await
            .error(415, "unsupported_media_type");
        request(
            addr,
            "POST",
            SINGLE,
            "application/json",
            &" ".repeat(HTTP_BODY_BYTES + 1),
        )
        .await
        .error(413, "body_too_large");
        exchange(
            addr,
            format!(
                "POST {SINGLE} HTTP/1.1\r\nHost: {addr}\r\nConnection: close\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n{:x}\r\n{}\r\n0\r\n\r\n",
                HTTP_BODY_BYTES + 1,
                " ".repeat(HTTP_BODY_BYTES + 1)
            ),
        ).await.error(413, "body_too_large");

        for input in [
            json!({"subject": "", "body": "  ", "format": "plain"}),
            json!({"subject": "", "body": "Synthetic\u{0000} body", "format": "plain"}),
            json!({"subject": "", "body": "é".repeat(MESSAGE_BYTES / 2 + 1), "format": "plain"}),
            json!({"subject": "x".repeat(4097), "body": "body", "format": "plain"}),
        ] {
            post_json(addr, SINGLE, &input)
                .await
                .error(422, "invalid_input");
        }
        for emails in [vec![], vec![email(); BATCH_ITEMS + 1]] {
            post_json(addr, BATCH, &json!({"emails": emails}))
                .await
                .error(422, "invalid_batch_size");
        }
        for input in [
            json!({}),
            json!({"emails": [[ "Synthetic subject", "Synthetic body", "plain" ]]}),
            json!([[email()]]),
        ] {
            post_json(addr, BATCH, &input)
                .await
                .error(400, "invalid_json");
        }
        post_json(
            addr,
            BATCH,
            &json!({"emails": [
                email(), {"subject":"s","body":" ","format":"plain"}
            ]}),
        )
        .await
        .error(422, "invalid_input");
        assert_eq!(submissions.load(Ordering::Relaxed), 0);

        let single = post_json(addr, SINGLE, &email()).await;
        assert_eq!(single.status, 200);
        assert_eq!(single.body, expected_json);
        let html =
            json!({"subject":"Synthetic subject", "body":"<p>Synthetic body</p>", "format":"html"});
        let batch = post_json(addr, BATCH, &json!({"emails": [html, email()]})).await;
        assert_eq!(batch.status, 200);
        assert_eq!(
            batch.body,
            json!({"results": [expected_json, expected_json]})
        );
        assert_eq!(submissions.load(Ordering::Relaxed), 3);

        publish_allowed.store(false, Ordering::Relaxed);
        post_json(addr, BATCH, &json!({"emails": [email(), email()]}))
            .await
            .error(503, "classification_unavailable");
        assert_eq!(submissions.load(Ordering::Relaxed), 5);
        publish_allowed.store(true, Ordering::Relaxed);
        assert_eq!(post_json(addr, SINGLE, &email()).await.body, expected_json);
    });
}

#[test]
fn served_openapi_matches_routes_and_classification_schema() {
    run(async {
        let addr = listener(None).await;
        let reply = request(addr, "GET", "/openapi.json", "application/json", "").await;
        assert_eq!(reply.status, 200);
        assert_eq!(reply.body["openapi"], "3.1.0");
        assert_eq!(reply.body["info"]["version"], API_VERSION);
        assert_eq!(reply.body["paths"].as_object().unwrap().len(), 6);
        for path in [
            "/health",
            "/version",
            "/openapi.json",
            "/classification-v1.schema.json",
        ] {
            assert!(reply.body["paths"][path]["get"]["responses"]["200"].is_object());
        }
        for path in [SINGLE, BATCH] {
            for status in ["200", "400", "413", "415", "422", "500", "503", "504"] {
                assert!(reply.body["paths"][path]["post"]["responses"][status].is_object());
            }
        }
        let components = &reply.body["components"]["schemas"];
        assert_eq!(
            components["Batch"]["properties"]["emails"]["maxItems"],
            BATCH_ITEMS
        );
        assert_eq!(
            components["BatchResult"]["properties"]["results"]["maxItems"],
            BATCH_ITEMS
        );
        assert_eq!(
            components["Email"]["properties"]["body"]["maxLength"],
            MESSAGE_BYTES
        );
        assert_eq!(
            reply.body["paths"][SINGLE]["post"]["responses"]["200"]["content"]["application/json"]
                ["schema"]["$ref"],
            "classification-v1.schema.json"
        );
        assert_eq!(
            components["BatchResult"]["properties"]["results"]["items"]["$ref"],
            "classification-v1.schema.json"
        );

        let schema = request(
            addr,
            "GET",
            "/classification-v1.schema.json",
            "application/json",
            "",
        )
        .await;
        assert_eq!(schema.status, 200);
        assert!(
            schema
                .headers
                .contains("content-type: application/schema+json")
        );
        assert_eq!(
            schema.body,
            serde_json::from_str::<Value>(CLASSIFICATION_SCHEMA).unwrap()
        );
    });
}
