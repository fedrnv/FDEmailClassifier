// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Versioned loopback HTTP transport for the in-process classifier SDK.

use std::{io, net::SocketAddr, sync::Arc};

use axum::{
    Json, Router,
    extract::{DefaultBodyLimit, FromRequestParts, Request, rejection::JsonRejection},
    http::{HeaderValue, StatusCode, header, request::Parts},
    middleware::{self, Next},
    response::{IntoResponse, Response},
    routing::{get, post},
};
use fdemailclassifier_core::sdk_v1::{
    BodyFormat, Classification, Classifier, EmailLimits, Error as SdkError, PreparedEmail,
    from_fields,
};
use serde::{
    Deserialize, Deserializer, Serialize,
    de::{MapAccess, Visitor, value::MapAccessDeserializer},
};
use tokio::net::TcpListener;

mod auth;
mod jobs;
mod metrics;

pub use metrics::{JobMetrics, ServiceMetrics};

const HTTP_BODY_BYTES: usize = 256 * 1024;
const MESSAGE_BYTES: usize = 16 * 1024;
const BATCH_ITEMS: usize = 8;
const API_VERSION: &str = "1";
const OPENAPI: &str = include_str!("../../../schemas/rest-api-v1.openapi.json");
const CLASSIFICATION_SCHEMA: &str = include_str!("../../../schemas/classification-v1.schema.json");

/// Checks current model and input authority immediately before a result leaves HTTP.
pub type PublicationCheck = Box<dyn FnOnce() -> bool + Send>;

type AuthorizationCheck = dyn Fn(&PreparedEmail) -> Option<PublicationCheck> + Send + Sync;

/// Combines an independently admitted SDK with the host's input authorization.
pub struct HostClassifier {
    sdk: Classifier,
    authorize: Box<AuthorizationCheck>,
    metrics: ServiceMetrics,
    bearer: Option<auth::Bearer>,
}

impl HostClassifier {
    /// The callback must check current model and input authority before submission.
    /// Its returned check must revalidate both against the same input grant just
    /// before publication, including when a batch took time to complete.
    pub fn new(
        sdk: Classifier,
        authorize: impl Fn(&PreparedEmail) -> Option<PublicationCheck> + Send + Sync + 'static,
    ) -> Self {
        Self {
            sdk,
            authorize: Box::new(authorize),
            metrics: ServiceMetrics::default(),
            bearer: None,
        }
    }

    /// Configure HTTP authentication for classification. Use a high-entropy
    /// secret from the embedding host's secret storage, encoded as 32 to 128
    /// unpadded base64url characters. Validation errors omit the credential.
    pub fn with_bearer_token(mut self, token: &str) -> io::Result<Self> {
        self.bearer = Some(auth::Bearer::new(token)?);
        Ok(self)
    }

    /// Obtain the service's read-only aggregate metrics handle before serving.
    pub fn metrics(&self) -> ServiceMetrics {
        self.metrics.clone()
    }
}

/// Bind explicitly to numeric loopback and serve using an optional host-admitted SDK.
/// The calling host owns input authorization and model admission. The HTTP API
/// accepts email fields only. Pass None for a metadata-only service. A host
/// classifier without a bearer token yields InvalidInput before binding.
pub async fn serve(addr: SocketAddr, classifier: Option<HostClassifier>) -> io::Result<()> {
    ensure_loopback(addr)?;
    let metrics = classifier
        .as_ref()
        .map(HostClassifier::metrics)
        .unwrap_or_default();
    let backend = classifier.map(configured_backend).transpose()?;
    let listener = TcpListener::bind(addr).await?;
    axum::serve(listener, routes(backend, metrics)).await
}

fn configured_backend(mut host: HostClassifier) -> io::Result<(Backend, auth::Gate)> {
    let gate = auth::Gate::new(host.bearer.take())?;
    Ok((Backend::Sdk(host), gate))
}

fn ensure_loopback(addr: SocketAddr) -> io::Result<()> {
    if addr.ip().is_loopback() {
        Ok(())
    } else {
        Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "loopback address required",
        ))
    }
}

enum Backend {
    Sdk(HostClassifier),
    #[cfg(test)]
    Synthetic(tests::Fixture),
    #[cfg(test)]
    Controlled(tests::ControlledFixture),
}

struct Classified {
    result: Classification,
    may_publish: PublicationCheck,
}

impl Classified {
    fn publish(self) -> Result<Classification, ApiError> {
        (self.may_publish)()
            .then_some(self.result)
            .ok_or(ApiError::Unavailable)
    }
}

impl Backend {
    async fn classify(&self, email: PreparedEmail) -> Result<Classified, ApiError> {
        let (result, may_publish): (_, PublicationCheck) = match self {
            Self::Sdk(host) => {
                let check = (host.authorize)(&email).ok_or(ApiError::Unavailable)?;
                (host.sdk.classify_async(email)?.await?, check)
            }
            #[cfg(test)]
            Self::Synthetic(fixture) => {
                (fixture.classify(email).await?, fixture.publication_check())
            }
            #[cfg(test)]
            Self::Controlled(fixture) => (fixture.classify(email).await?, Box::new(|| true)),
        };
        result.validate().map_err(|_| ApiError::Failed)?;
        Ok(Classified {
            result,
            may_publish,
        })
    }
}

struct ClassificationService {
    backend: Backend,
    jobs: jobs::Scheduler,
    gate: auth::Gate,
}

type AppState = Option<Arc<ClassificationService>>;

fn routes(backend: Option<(Backend, auth::Gate)>, metrics: ServiceMetrics) -> Router {
    Router::new()
        .route("/health", get(|| async { Json(Health { status: "ok" }) }))
        .route(
            "/version",
            get(|| async {
                Json(Version {
                    api_version: API_VERSION,
                    service_version: env!("CARGO_PKG_VERSION"),
                })
            }),
        )
        .route("/v1/classify", post(classify))
        .route("/v1/classify/batch", post(classify_batch))
        .route(
            "/openapi.json",
            get(|| async { ([(header::CONTENT_TYPE, "application/json")], OPENAPI) }),
        )
        .route(
            "/classification-v1.schema.json",
            get(|| async {
                (
                    [(header::CONTENT_TYPE, "application/schema+json")],
                    CLASSIFICATION_SCHEMA,
                )
            }),
        )
        .fallback(|| async { ApiError::NotFound })
        .method_not_allowed_fallback(|| async { ApiError::Method })
        .layer(DefaultBodyLimit::max(HTTP_BODY_BYTES))
        .layer(middleware::from_fn(local_request))
        .with_state(backend.map(|(backend, gate)| {
            Arc::new(ClassificationService {
                backend,
                jobs: jobs::Scheduler::new(metrics),
                gate,
            })
        }))
}

async fn local_request(request: Request, next: Next) -> Result<Response, ApiError> {
    let mut hosts = request.headers().get_all(header::HOST).iter();
    let host = hosts.next().and_then(|value| value.to_str().ok());
    // Require origin-form and numeric loopback Host values. Hostnames that
    // resolve to loopback still carry their original name in this header.
    if request.uri().authority().is_some()
        || hosts.next().is_some()
        || !host.is_some_and(|host| {
            matches!(host, "127.0.0.1" | "[::1]")
                || host
                    .parse::<SocketAddr>()
                    .is_ok_and(|addr| addr.ip().is_loopback())
        })
    {
        return Err(ApiError::InvalidHost);
    }
    if request.headers().contains_key(header::ORIGIN)
        || request
            .headers()
            .contains_key(header::ACCESS_CONTROL_REQUEST_METHOD)
    {
        return Err(ApiError::InvalidOrigin);
    }
    let mut response = next.run(request).await;
    response
        .headers_mut()
        .insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    Ok(response)
}

#[derive(Serialize)]
struct Health {
    status: &'static str,
}

#[derive(Serialize)]
struct Version {
    api_version: &'static str,
    service_version: &'static str,
}

// Serde structs also accept positional sequences. Constrain JSON to objects
// at each input boundary while retaining the struct's duplicate-field checks.
struct Object<T>(T);

impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        struct ObjectVisitor<T>(std::marker::PhantomData<T>);

        impl<'de, T: Deserialize<'de>> Visitor<'de> for ObjectVisitor<T> {
            type Value = Object<T>;

            fn expecting(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                formatter.write_str("an object")
            }

            fn visit_map<M: MapAccess<'de>>(self, map: M) -> Result<Self::Value, M::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }

        deserializer.deserialize_map(ObjectVisitor(std::marker::PhantomData))
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Email {
    subject: String,
    body: String,
    format: Format,
}

#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
enum Format {
    Plain,
    Html,
}

impl Email {
    fn prepare(self) -> Result<PreparedEmail, ApiError> {
        if self.subject.len() + self.body.len() > MESSAGE_BYTES
            || self.subject.chars().count() > 4096
        {
            return Err(ApiError::InvalidInput);
        }
        let format = match self.format {
            Format::Plain => BodyFormat::Plain,
            Format::Html => BodyFormat::Html,
        };
        let email = from_fields(&self.subject, &self.body, format, EmailLimits::default())
            .map_err(|_| ApiError::InvalidInput)?;
        if email.subject_truncated()
            || email.body_truncated()
            || email.subject().len() + email.body().len() > MESSAGE_BYTES
        {
            return Err(ApiError::InvalidInput);
        }
        Ok(email)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Batch {
    emails: Vec<Object<Email>>,
}

#[derive(Serialize)]
struct BatchResult {
    results: Vec<Classification>,
}

struct Admitted(Arc<ClassificationService>);

impl FromRequestParts<AppState> for Admitted {
    type Rejection = ApiError;

    async fn from_request_parts(
        parts: &mut Parts,
        state: &AppState,
    ) -> Result<Self, Self::Rejection> {
        let service = state.as_ref().ok_or(ApiError::Unavailable)?;
        service.gate.admit(&parts.headers)?;
        Ok(Self(service.clone()))
    }
}

async fn classify(
    Admitted(service): Admitted,
    input: Result<Json<Object<Email>>, JsonRejection>,
) -> Result<Json<Classification>, ApiError> {
    let Json(Object(email)) = input?;
    let email = email.prepare()?;
    service
        .jobs
        .run(async { Ok(Json(service.backend.classify(email).await?.publish()?)) })
        .await
}

async fn classify_batch(
    Admitted(service): Admitted,
    input: Result<Json<Object<Batch>>, JsonRejection>,
) -> Result<Json<BatchResult>, ApiError> {
    let Json(Object(Batch { emails })) = input?;
    if !(1..=BATCH_ITEMS).contains(&emails.len()) {
        return Err(ApiError::BatchSize);
    }
    let prepared = emails
        .into_iter()
        .map(|Object(email)| email.prepare())
        .collect::<Result<Vec<_>, _>>()?;
    service
        .jobs
        .run(async {
            let mut results = Vec::with_capacity(prepared.len());
            for email in prepared {
                results.push(service.backend.classify(email).await?);
            }
            let results = results
                .into_iter()
                .map(Classified::publish)
                .collect::<Result<_, _>>()?;
            Ok(Json(BatchResult { results }))
        })
        .await
}

#[derive(Debug)]
enum ApiError {
    InvalidHost,
    InvalidOrigin,
    Unauthorized,
    RateLimited,
    InvalidJson,
    InvalidInput,
    BodyTooLarge,
    MediaType,
    BatchSize,
    Unavailable,
    Busy,
    Timeout,
    Failed,
    NotFound,
    Method,
}

impl From<JsonRejection> for ApiError {
    fn from(error: JsonRejection) -> Self {
        match error.status() {
            StatusCode::UNSUPPORTED_MEDIA_TYPE => Self::MediaType,
            StatusCode::PAYLOAD_TOO_LARGE => Self::BodyTooLarge,
            _ => Self::InvalidJson,
        }
    }
}

impl From<SdkError> for ApiError {
    fn from(error: SdkError) -> Self {
        match error {
            SdkError::InputRejected => Self::InvalidInput,
            SdkError::Busy | SdkError::ResourceLimit => Self::Busy,
            SdkError::Timeout => Self::Timeout,
            SdkError::Unavailable | SdkError::Cancelled => Self::Unavailable,
            SdkError::InvalidLimits | SdkError::ClassificationFailed => Self::Failed,
        }
    }
}

#[derive(Serialize)]
struct ErrorBody {
    error: &'static str,
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        use StatusCode as Status;
        let (status, error) = match self {
            Self::InvalidHost => (Status::BAD_REQUEST, "invalid_host"),
            Self::InvalidOrigin => (Status::FORBIDDEN, "origin_forbidden"),
            Self::Unauthorized => (Status::UNAUTHORIZED, "unauthorized"),
            Self::RateLimited => (Status::TOO_MANY_REQUESTS, "rate_limited"),
            Self::InvalidJson => (Status::BAD_REQUEST, "invalid_json"),
            Self::InvalidInput => (Status::UNPROCESSABLE_ENTITY, "invalid_input"),
            Self::BatchSize => (Status::UNPROCESSABLE_ENTITY, "invalid_batch_size"),
            Self::BodyTooLarge => (Status::PAYLOAD_TOO_LARGE, "body_too_large"),
            Self::MediaType => (Status::UNSUPPORTED_MEDIA_TYPE, "unsupported_media_type"),
            Self::Unavailable => (Status::SERVICE_UNAVAILABLE, "classification_unavailable"),
            Self::Busy => (Status::SERVICE_UNAVAILABLE, "classification_busy"),
            Self::Timeout => (Status::GATEWAY_TIMEOUT, "classification_timeout"),
            Self::Failed => (Status::INTERNAL_SERVER_ERROR, "classification_failed"),
            Self::NotFound => (Status::NOT_FOUND, "not_found"),
            Self::Method => (Status::METHOD_NOT_ALLOWED, "method_not_allowed"),
        };
        let mut response = (status, Json(ErrorBody { error })).into_response();
        let headers = response.headers_mut();
        headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
        match self {
            Self::Unauthorized => {
                headers.insert(header::WWW_AUTHENTICATE, HeaderValue::from_static("Bearer"));
            }
            Self::RateLimited => {
                headers.insert(header::RETRY_AFTER, HeaderValue::from_static("1"));
            }
            _ => {}
        }
        response
    }
}

#[cfg(test)]
mod tests;
