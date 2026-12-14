// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    io::{Read, Write},
    net::TcpStream,
    sync::{
        Mutex,
        atomic::{AtomicBool, AtomicUsize, Ordering},
    },
    time::{Duration, Instant},
};

use fdemailclassifier_core::{
    runtime::selected::synthetic::{SyntheticSelectedSession, session},
    schema::{Assessment, Priority, SchemaVersion, Security, Status, SuggestedAction, Topic},
    sdk_v1::Settings,
};
use serde_json::{Value, json};
use tokio::{
    sync::{mpsc, oneshot},
    time::{sleep, timeout},
};

use super::*;

const TEST_TIMEOUT: Duration = Duration::from_secs(10);
const TEST_TOKEN: &str = "synthetic-only-bearer-fixture-token";

fn test_gate() -> auth::Gate {
    auth::Gate::new(Some(auth::Bearer::new(TEST_TOKEN).unwrap())).unwrap()
}

pub(super) struct ControlledFixture(mpsc::Sender<Submission>);

struct Submission {
    subject: String,
    result: oneshot::Sender<Result<Classification, SdkError>>,
}

impl ControlledFixture {
    pub(super) async fn classify(&self, email: PreparedEmail) -> Result<Classification, SdkError> {
        let (result, completed) = oneshot::channel();
        self.0
            .send(Submission {
                subject: email.subject().to_owned(),
                result,
            })
            .await
            .unwrap_or_else(|_| panic!("test submission receiver closed"));
        completed.await.expect("test must complete the submission")
    }
}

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
    listener_with_metrics(backend, ServiceMetrics::default()).await
}

async fn listener_with_metrics(backend: Option<Backend>, metrics: ServiceMetrics) -> SocketAddr {
    listener_with_gate(backend.map(|backend| (backend, test_gate())), metrics).await
}

async fn listener_with_gate(
    backend: Option<(Backend, auth::Gate)>,
    metrics: ServiceMetrics,
) -> SocketAddr {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move {
        axum::serve(listener, routes(backend, metrics))
            .await
            .unwrap()
    });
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
    read_reply(connect(addr, request).await).await
}

async fn connect(addr: SocketAddr, request: String) -> TcpStream {
    tokio::task::spawn_blocking(move || {
        let mut connection = TcpStream::connect_timeout(&addr, TEST_TIMEOUT).unwrap();
        connection.set_read_timeout(Some(TEST_TIMEOUT)).unwrap();
        connection.set_write_timeout(Some(TEST_TIMEOUT)).unwrap();
        connection.write_all(request.as_bytes()).unwrap();
        connection
    })
    .await
    .unwrap()
}

async fn read_reply(mut connection: TcpStream) -> Reply {
    tokio::task::spawn_blocking(move || {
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
    exchange(addr, wire_request(addr, method, path, content_type, body)).await
}

fn wire_request(
    addr: SocketAddr,
    method: &str,
    path: &str,
    content_type: &str,
    body: &str,
) -> String {
    let authorization = if method == "POST" {
        format!("Authorization: Bearer {TEST_TOKEN}\r\n")
    } else {
        String::new()
    };
    format!(
        "{method} {path} HTTP/1.1\r\nHost: {addr}\r\n{authorization}Connection: close\r\nContent-Type: {content_type}\r\nContent-Length: {}\r\n\r\n{body}",
        body.len()
    )
}

async fn post_json(addr: SocketAddr, path: &str, body: &Value) -> Reply {
    request(addr, "POST", path, "application/json", &body.to_string()).await
}

const SINGLE: &str = "/v1/classify";
const BATCH: &str = "/v1/classify/batch";

fn email() -> Value {
    json!({"subject": "Synthetic subject", "body": "Synthetic body", "format": "plain"})
}

fn tagged_email(subject: &str) -> Value {
    json!({"subject": subject, "body": "synthetic input body sentinel", "format": "plain"})
}

async fn start_post(addr: SocketAddr, path: &str, body: Value) -> TcpStream {
    connect(
        addr,
        wire_request(addr, "POST", path, "application/json", &body.to_string()),
    )
    .await
}

async fn next_submission(
    submissions: &mut mpsc::Receiver<Submission>,
    subject: &str,
) -> oneshot::Sender<Result<Classification, SdkError>> {
    let submission = timeout(TEST_TIMEOUT, submissions.recv())
        .await
        .unwrap()
        .unwrap();
    assert_eq!(submission.subject, subject);
    submission.result
}

async fn wait_for_metrics(metrics: &ServiceMetrics, ready: impl Fn(JobMetrics) -> bool) {
    timeout(TEST_TIMEOUT, async {
        while !ready(metrics.snapshot()) {
            sleep(Duration::from_millis(1)).await;
        }
    })
    .await
    .unwrap_or_else(|_| panic!("metrics did not settle: {:?}", metrics.snapshot()));
}

fn advisory(topic: Topic) -> Classification {
    Classification {
        schema_version: SchemaVersion::V1,
        status: Status::Classified,
        topics: vec![topic],
        priority: Priority::Normal,
        security: Security {
            spam: Assessment::Unknown,
            phishing: Assessment::Unknown,
            malware: Assessment::Unknown,
        },
        suggested_action: SuggestedAction::Review,
    }
}

#[test]
fn shared_job_limits_cancel_disconnected_clients_and_recover() {
    run(async {
        let metrics = ServiceMetrics::default();
        let (fixture, mut submissions) = mpsc::channel(8);
        let addr = listener_with_metrics(
            Some(Backend::Controlled(ControlledFixture(fixture))),
            metrics.clone(),
        )
        .await;
        let failed_batch = start_post(
            addr,
            BATCH,
            json!({"emails": [tagged_email("failed batch first"), tagged_email("failed batch second")]}),
        )
        .await;
        let first = next_submission(&mut submissions, "failed batch first").await;
        let disconnected_active = start_post(addr, SINGLE, tagged_email("active disconnect")).await;
        let mut active = next_submission(&mut submissions, "active disconnect").await;

        let disconnected_queued = start_post(addr, SINGLE, tagged_email("queued disconnect")).await;
        wait_for_metrics(&metrics, |m| m.active == jobs::ACTIVE_JOBS && m.queued == 1).await;
        let ordered_batch = start_post(
            addr,
            BATCH,
            json!({"emails": [tagged_email("ordered first"), tagged_email("ordered second")]}),
        )
        .await;
        wait_for_metrics(&metrics, |m| m.queued == 2).await;
        let mut queued_singles = Vec::new();
        for (index, subject) in ["queued first single", "queued second single"]
            .into_iter()
            .enumerate()
        {
            queued_singles.push((
                subject,
                start_post(addr, SINGLE, tagged_email(subject)).await,
            ));
            wait_for_metrics(&metrics, |m| m.queued == index + 3).await;
        }
        assert_eq!(metrics.snapshot().queued, jobs::WAITING_JOBS);
        assert!(matches!(
            submissions.try_recv(),
            Err(mpsc::error::TryRecvError::Empty)
        ));

        post_json(addr, SINGLE, &tagged_email("rejected single"))
            .await
            .error(503, "classification_busy");
        post_json(
            addr,
            BATCH,
            &json!({"emails": [tagged_email("rejected batch")]}),
        )
        .await
        .error(503, "classification_busy");
        let saturated = metrics.snapshot();
        assert_eq!(saturated.rejected, 2);
        post_json(
            addr,
            BATCH,
            &json!({"emails": [
                tagged_email("valid before invalid"), {"subject":"s","body":" ","format":"plain"}
            ]}),
        )
        .await
        .error(422, "invalid_input");
        assert_eq!(metrics.snapshot(), saturated);
        assert!(matches!(
            submissions.try_recv(),
            Err(mpsc::error::TryRecvError::Empty)
        ));

        drop(disconnected_queued);
        wait_for_metrics(&metrics, |m| m.cancelled_while_queued == 1 && m.queued == 3).await;
        drop(disconnected_active);
        timeout(TEST_TIMEOUT, active.closed()).await.unwrap();
        let ordered_first = next_submission(&mut submissions, "ordered first").await;
        assert_eq!(metrics.snapshot().cancelled_while_active, 1);
        assert_eq!(metrics.snapshot().active, jobs::ACTIVE_JOBS);

        let work = advisory(Topic::Work);
        let travel = advisory(Topic::Travel);
        first.send(Ok(work.clone())).unwrap();
        next_submission(&mut submissions, "failed batch second")
            .await
            .send(Err(SdkError::Timeout))
            .unwrap();
        read_reply(failed_batch)
            .await
            .error(504, "classification_timeout");

        // The released slot is handed to the oldest waiting single. Finish
        // both queued singles while the other slot holds the ordered batch.
        for (subject, socket) in queued_singles {
            next_submission(&mut submissions, subject)
                .await
                .send(Ok(work.clone()))
                .unwrap();
            let reply = read_reply(socket).await;
            assert_eq!(reply.status, 200);
            assert_eq!(reply.body, json!(work));
        }
        ordered_first.send(Ok(travel.clone())).unwrap();
        next_submission(&mut submissions, "ordered second")
            .await
            .send(Ok(work.clone()))
            .unwrap();
        let reply = read_reply(ordered_batch).await;
        assert_eq!(reply.status, 200);
        assert_eq!(reply.body, json!({"results": [travel, work]}));

        let retry = start_post(addr, SINGLE, tagged_email("rejected single")).await;
        next_submission(&mut submissions, "rejected single")
            .await
            .send(Ok(work.clone()))
            .unwrap();
        let reply = read_reply(retry).await;
        assert_eq!(reply.status, 200);
        assert_eq!(reply.body, json!(work));
        let snapshot = metrics.snapshot();
        assert_eq!(
            snapshot,
            JobMetrics {
                active: 0,
                queued: 0,
                succeeded: 4,
                failed: 1,
                rejected: 2,
                cancelled_while_queued: 1,
                cancelled_while_active: 1,
                total_queue_time: snapshot.total_queue_time,
                total_active_time: snapshot.total_active_time,
            }
        );
        assert!(!snapshot.total_queue_time.is_zero());
        assert!(!snapshot.total_active_time.is_zero());
        let metrics_output = format!("{snapshot:?}");
        for input in [
            "synthetic input body sentinel",
            "rejected single",
            "ordered first",
        ] {
            assert!(!metrics_output.contains(input));
        }
    });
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
            .error(503, "classification_unavailable");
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
                "POST {SINGLE} HTTP/1.1\r\nHost: {addr}\r\nAuthorization: Bearer {TEST_TOKEN}\r\nConnection: close\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n{:x}\r\n{}\r\n0\r\n\r\n",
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
fn bearer_origin_and_shared_rate_limit_precede_body_and_scheduler() {
    run(async {
        let Err(missing_token) = auth::Gate::new(None) else {
            panic!("classification gate accepted missing configuration");
        };
        assert_eq!(missing_token.kind(), io::ErrorKind::InvalidInput);
        for token in [
            "",
            "too-short",
            "synthetic invalid token fixture value",
            &"x".repeat(129),
        ] {
            let Err(error) = auth::Bearer::new(token) else {
                panic!("malformed token accepted");
            };
            assert_eq!(error.kind(), io::ErrorKind::InvalidInput);
            assert_eq!(
                error.to_string(),
                "expected a 32 to 128 character base64url bearer token"
            );
        }

        let metrics = ServiceMetrics::default();
        let (fixture, mut submissions) = mpsc::channel(8);
        let mut gate = test_gate();
        let now = Arc::new(Mutex::new(Instant::now()));
        let clock = now.clone();
        gate.clock = Box::new(move || *clock.lock().unwrap());
        let addr = listener_with_gate(
            Some((Backend::Controlled(ControlledFixture(fixture)), gate)),
            metrics.clone(),
        )
        .await;

        // Declare an unread body and wait for a final response. A body
        // extractor here would stall or trigger an interim 100 response.
        let base = |method: &str, path: &str, headers: &str| {
            format!(
                "{method} {path} HTTP/1.1\r\nHost: {addr}\r\nConnection: close\r\n\
                 Content-Type: application/json\r\nExpect: 100-continue\r\n\
                 Content-Length: 256000\r\n{headers}\r\n"
            )
        };
        let origin = "https://synthetic-origin.example";
        let auth = format!("Authorization: bEaReR {TEST_TOKEN}\r\n");
        for (path, headers) in [
            (SINGLE, String::new()),
            (
                BATCH,
                "Authorization: Basic synthetic-secret-fixture\r\n".to_owned(),
            ),
            (
                SINGLE,
                "Authorization: Bearer synthetically-wrong-token-xxxxxxxx\r\n".to_owned(),
            ),
            (BATCH, "Authorization: Bearer\r\n".to_owned()),
            (SINGLE, format!("{auth}{auth}")),
            (
                BATCH,
                format!("Authorization: Bearer {TEST_TOKEN}, Bearer {TEST_TOKEN}\r\n"),
            ),
            (SINGLE, format!("Cookie: token={TEST_TOKEN}\r\n")),
        ] {
            let reply = exchange(addr, base("POST", path, &headers)).await;
            assert!(reply.headers.contains("www-authenticate: Bearer"));
            assert!(reply.headers.contains("cache-control: no-store"));
            assert!(!reply.headers.contains(TEST_TOKEN));
            reply.error(401, "unauthorized");
        }
        exchange(
            addr,
            base("POST", &format!("{BATCH}?access_token={TEST_TOKEN}"), ""),
        )
        .await
        .error(401, "unauthorized");
        for (method, path, headers) in [
            ("POST", SINGLE, format!("{auth}Origin: {origin}\r\n")),
            ("POST", BATCH, format!("{auth}Origin: null\r\n")),
            ("POST", SINGLE, format!("{auth}Origin: http://{addr}\r\n")),
            (
                "OPTIONS",
                BATCH,
                "Access-Control-Request-Method: POST\r\n".to_owned(),
            ),
        ] {
            let reply = exchange(addr, base(method, path, &headers)).await;
            assert!(!reply.headers.contains("access-control-allow-"));
            assert!(!reply.headers.contains(origin));
            reply.error(403, "origin_forbidden");
        }
        assert_eq!(metrics.snapshot(), JobMetrics::default());
        assert!(submissions.try_recv().is_err());

        for (path, input) in [(SINGLE, email()), (BATCH, json!({"emails": [email()]}))] {
            let body = input.to_string();
            let pending = connect(
                addr,
                format!(
                    "POST {path} HTTP/1.1\r\nHost: {addr}\r\nConnection: close\r\n{auth}\
                         Content-Type: application/json\r\nContent-Length: {}\r\n\r\n{body}",
                    body.len()
                ),
            )
            .await;
            next_submission(&mut submissions, "Synthetic subject")
                .await
                .send(Ok(advisory(Topic::Finance)))
                .unwrap();
            assert_eq!(read_reply(pending).await.status, 200);
        }
        let previous = metrics.snapshot();
        for _ in 2..auth::BURST_REQUESTS {
            request(addr, "POST", SINGLE, "application/json", "{")
                .await
                .error(400, "invalid_json");
        }
        for path in [SINGLE, BATCH] {
            let reply = exchange(addr, base("POST", path, &auth)).await;
            assert!(reply.headers.contains("retry-after: 1"));
            assert!(reply.headers.contains("cache-control: no-store"));
            reply.error(429, "rate_limited");
        }
        assert_eq!(metrics.snapshot(), previous);
        assert!(submissions.try_recv().is_err());

        *now.lock().unwrap() += Duration::from_millis(100);
        let pending = start_post(addr, BATCH, json!({"emails": [email()]})).await;
        next_submission(&mut submissions, "Synthetic subject")
            .await
            .send(Ok(advisory(Topic::Finance)))
            .unwrap();
        assert_eq!(read_reply(pending).await.status, 200);
        exchange(addr, base("POST", SINGLE, &auth))
            .await
            .error(429, "rate_limited");
        assert_eq!(metrics.snapshot().succeeded, 3);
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
            assert!(reply.body["paths"][path]["get"]["responses"]["403"].is_object());
            assert!(reply.body["paths"][path]["get"].get("security").is_none());
        }
        for path in [SINGLE, BATCH] {
            for status in [
                "200", "400", "401", "403", "413", "415", "422", "429", "500", "503", "504",
            ] {
                assert!(reply.body["paths"][path]["post"]["responses"][status].is_object());
            }
            assert_eq!(
                reply.body["paths"][path]["post"]["security"],
                json!([{"BearerAuth": []}])
            );
        }
        let contract = &reply.body["components"];
        assert_eq!(
            contract["securitySchemes"]["BearerAuth"]["scheme"],
            "bearer"
        );
        assert_eq!(
            contract["responses"]["Unauthorized"]["headers"]["WWW-Authenticate"]["schema"]["const"],
            "Bearer"
        );
        assert_eq!(
            contract["responses"]["RateLimited"]["headers"]["Retry-After"]["schema"]["const"],
            1
        );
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
