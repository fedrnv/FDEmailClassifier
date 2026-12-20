// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Host-scoped CPU topics and opaque, exact-input request results.

use super::*;
use crate::email::{self, BodyFormat};
use crate::models::selected::{
    compact_topics::CompactTopicsCandidate, topics::PreliminaryTopicsCandidate,
    use_authority::SignedUseInputs,
};
use std::path::PathBuf;
use std::sync::atomic::AtomicU64;

const PROFILE: SelectedModelProfile = SelectedModelProfile {
    provider_833: true,
    provider_1234: false,
    base_encoder: false,
};

/// A fully prepared candidate for one of the supported topic backends.
#[derive(Clone)]
pub enum TopicsCandidate {
    Retained(Arc<PreliminaryTopicsCandidate>),
    Compact(Arc<CompactTopicsCandidate>),
}

impl TopicsCandidate {
    fn recheck(&self, signed: &SignedUseInputs<'_>) -> Result<(), crate::models::RegistryError> {
        match self {
            Self::Retained(candidate) => candidate.recheck(signed),
            Self::Compact(candidate) => candidate.recheck(signed),
        }
    }

    fn is_same_instance(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::Retained(a), Self::Retained(b)) => Arc::ptr_eq(a, b),
            (Self::Compact(a), Self::Compact(b)) => Arc::ptr_eq(a, b),
            _ => false,
        }
    }
}

struct Authority {
    candidate: TopicsCandidate,
    status: ModelDigest,
    invalidated: AtomicBool,
    last_checked_at: AtomicU64,
    _guard: Box<dyn Send + Sync>,
}

impl Authority {
    fn check(&self, signed: &SignedUseInputs<'_>) -> Result<(), RuntimeError> {
        if signed.context.status_digest != self.status {
            // The context's digest is the host's trusted current pointer.
            // A session that observed a different pointer cannot use the old one.
            self.invalidated.store(true, Ordering::Release);
        }
        if self.invalidated.load(Ordering::Acquire) {
            return Err(RuntimeError::Unavailable);
        }
        self.candidate
            .recheck(signed)
            .map_err(|_| RuntimeError::Unavailable)?;
        let now = signed.context.now_utc_seconds;
        if now < self.last_checked_at.fetch_max(now, Ordering::AcqRel)
            || self.invalidated.load(Ordering::Acquire)
        {
            return Err(RuntimeError::Unavailable);
        }
        Ok(())
    }
}

/// A host-controlled topic session. The host owns the trusted clock, current
/// authority pointer, rights, and the final atomic publication fence.
pub struct TopicsRuntime {
    worker: SelectedRuntime,
    authority: Arc<Authority>,
    closed: Arc<AtomicBool>,
}

impl TopicsRuntime {
    /// Open exactly the verified topic artifacts. The guard keeps the host
    /// allocation alive through native teardown, including a startup timeout.
    /// On Windows, staging must be a host-controlled absolute local directory.
    /// These objects must be used only in their origin process.
    pub fn start_host_controlled(
        candidate: Arc<PreliminaryTopicsCandidate>,
        signed: &SignedUseInputs<'_>,
        staging: Option<PathBuf>,
        guard: Box<dyn Send + Sync>,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        Self::start_candidate(
            TopicsCandidate::Retained(candidate),
            signed,
            staging,
            guard,
            config,
            limits,
        )
    }

    /// Start the exact verified compact or retained model with the same bounded
    /// request worker and publication checks. Compact weights stay in memory.
    pub fn start_candidate(
        candidate: TopicsCandidate,
        signed: &SignedUseInputs<'_>,
        staging: Option<PathBuf>,
        guard: Box<dyn Send + Sync>,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        if config.device != Device::Cpu {
            return Err(RuntimeError::InvalidLimits);
        }
        let authority = Arc::new(Authority {
            candidate: candidate.clone(),
            status: signed.context.status_digest,
            invalidated: AtomicBool::new(false),
            last_checked_at: AtomicU64::new(signed.context.now_utc_seconds),
            _guard: guard,
        });
        authority.check(signed)?;
        let budget = GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone();
        let worker_authority = Arc::clone(&authority);
        let worker = match candidate {
            TopicsCandidate::Retained(candidate) => {
                #[cfg(windows)]
                let staging = staging
                    .filter(|path| path.is_absolute())
                    .ok_or(RuntimeError::InvalidLimits)?;
                #[cfg(target_os = "linux")]
                if staging.is_some() {
                    return Err(RuntimeError::InvalidLimits);
                }
                SelectedRuntime::start_inner_bound_controlled_with_profile(
                    move |shutdown| {
                        let storage = || {
                            #[cfg(windows)]
                            {
                                candidate.model().windows_for_native(&staging)
                            }
                            #[cfg(target_os = "linux")]
                            {
                                candidate.model().seal_for_native()
                            }
                        };
                        if shutdown.load(Ordering::Acquire) {
                            return Err(InferenceError::Cancelled);
                        }
                        let snapshot =
                            Arc::new(storage().map_err(|_| InferenceError::ModelUnavailable)?);
                        if shutdown.load(Ordering::Acquire) {
                            return Err(InferenceError::Cancelled);
                        }
                        let prompt = candidate.evaluated_prompt_arc();
                        let model = retained_model(&snapshot, Some(Arc::clone(&prompt)))?;
                        let native = inference::load_topics(&model, config)?;
                        Ok(Components {
                            provider_833: Some(native),
                            provider_1234: None,
                            base_encoder: None,
                            prompt_833: Arc::clone(&prompt),
                            prompt_1234: prompt,
                            security: SecuritySource::Topics {
                                _guard: Box::new(worker_authority),
                            },
                            _preparation_slot: None,
                        })
                    },
                    config,
                    limits,
                    budget,
                    None,
                    PROFILE,
                )?
            }
            TopicsCandidate::Compact(candidate) => {
                if staging.is_some() {
                    return Err(RuntimeError::InvalidLimits);
                }
                SelectedRuntime::start_worker_controlled(
                    move |_| {
                        Ok(move |email: &PreparedEmail, _, control: &Control| {
                            let _authority = &worker_authority;
                            let topic = candidate.classify(email, control);
                            if control.should_stop() {
                                return Err(stopped(control));
                            }
                            let missing = Decision::Abstained(
                                crate::schema::calibration::Abstention::Unsupported,
                            );
                            Ok(SelectedOutcome {
                                general: classifier::SelectedGeneralFields::from_topics(
                                    topic.into_iter().collect(),
                                ),
                                spam: missing,
                                phishing: missing,
                            })
                        })
                    },
                    config,
                    limits,
                    budget,
                    None,
                    1,
                )?
            }
        };
        Ok(Self {
            worker,
            authority,
            closed: Arc::new(AtomicBool::new(false)),
        })
    }

    /// Check the host's current authority immediately before queuing the exact
    /// input. Only the matching opaque request can yield its pending result.
    pub fn submit_bound(
        &self,
        subject: &str,
        body: &str,
        format: BodyFormat,
        signed: &SignedUseInputs<'_>,
        settings: Settings,
    ) -> Result<TopicsRequest, RuntimeError> {
        self.authority.check(signed)?;
        let input = exact_input(subject, body, format)?;
        let email = email::from_fields(subject, body, format, email::Limits::default())
            .map_err(|_| RuntimeError::InputRejected)?;
        let request = self.worker.submit(email, settings)?;
        let signal = TopicsCancellation {
            native: request.cancellation_handle(),
            cancelled: Arc::new(AtomicBool::new(false)),
        };
        Ok(TopicsRequest {
            request,
            binding: ResultBinding {
                authority: Arc::clone(&self.authority),
                input,
                receipt: Arc::new(()),
                cancelled: Arc::clone(&signal.cancelled),
                closed: Arc::clone(&self.closed),
            },
            signal,
        })
    }
}

impl Drop for TopicsRuntime {
    fn drop(&mut self) {
        self.closed.store(true, Ordering::Release);
    }
}

fn exact_input(subject: &str, body: &str, format: BodyFormat) -> Result<[u8; 32], RuntimeError> {
    if subject.len().saturating_add(body.len()) > MAX_MESSAGE_BYTES {
        return Err(RuntimeError::InputRejected);
    }
    let mut digest = Sha256::new();
    digest.update(b"fdec-topics-request-input/v1\0");
    digest.update([u8::from(matches!(format, BodyFormat::Html))]);
    for value in [subject, body] {
        digest.update((value.len() as u64).to_be_bytes());
        digest.update(value.as_bytes());
    }
    Ok(digest.finalize().into())
}

pub struct TopicsRequest {
    request: SelectedRequest,
    binding: ResultBinding,
    signal: TopicsCancellation,
}

/// An opaque identity for a single request, including requests with identical input.
pub struct TopicsRequestReceipt(Arc<()>);

#[derive(Clone)]
pub struct TopicsCancellation {
    native: SelectedCancellationHandle,
    cancelled: Arc<AtomicBool>,
}

impl TopicsCancellation {
    pub fn cancel(&self) {
        self.cancelled.store(true, Ordering::Release);
        self.native.cancel();
    }
}

impl TopicsRequest {
    pub fn receipt(&self) -> TopicsRequestReceipt {
        TopicsRequestReceipt(Arc::clone(&self.binding.receipt))
    }

    pub fn cancellation_handle(&self) -> TopicsCancellation {
        self.signal.clone()
    }

    pub fn wait(self) -> Result<TopicsPendingResult, RuntimeError> {
        let classification = self.request.wait_classification()?;
        self.binding.check_active()?;
        Ok(TopicsPendingResult {
            binding: self.binding,
            classification,
        })
    }
}

struct ResultBinding {
    authority: Arc<Authority>,
    input: [u8; 32],
    receipt: Arc<()>,
    cancelled: Arc<AtomicBool>,
    closed: Arc<AtomicBool>,
}

impl ResultBinding {
    fn check_active(&self) -> Result<(), RuntimeError> {
        if self.cancelled.load(Ordering::Acquire) || self.closed.load(Ordering::Acquire) {
            return Err(RuntimeError::Cancelled);
        }
        Ok(())
    }
}

pub struct TopicsPendingResult {
    binding: ResultBinding,
    classification: Classification,
}

impl TopicsPendingResult {
    pub fn bind(
        self,
        subject: &str,
        body: &str,
        format: BodyFormat,
        receipt: &TopicsRequestReceipt,
        candidate: &Arc<PreliminaryTopicsCandidate>,
        signed: &SignedUseInputs<'_>,
    ) -> Result<TopicsBoundResult, RuntimeError> {
        self.bind_candidate(
            subject,
            body,
            format,
            receipt,
            &TopicsCandidate::Retained(Arc::clone(candidate)),
            signed,
        )
    }

    /// Bind the exact candidate instance, including the compact backend.
    pub fn bind_candidate(
        self,
        subject: &str,
        body: &str,
        format: BodyFormat,
        receipt: &TopicsRequestReceipt,
        candidate: &TopicsCandidate,
        signed: &SignedUseInputs<'_>,
    ) -> Result<TopicsBoundResult, RuntimeError> {
        if !Arc::ptr_eq(&receipt.0, &self.binding.receipt)
            || exact_input(subject, body, format)? != self.binding.input
        {
            return Err(RuntimeError::InputRejected);
        }
        if !candidate.is_same_instance(&self.binding.authority.candidate) {
            return Err(RuntimeError::Unavailable);
        }
        self.binding.authority.check(signed)?;
        self.binding.check_active()?;
        Ok(TopicsBoundResult {
            binding: self.binding,
            classification: self.classification,
        })
    }
}

pub struct TopicsBoundResult {
    binding: ResultBinding,
    classification: Classification,
}

impl TopicsBoundResult {
    pub fn classification(
        &self,
        signed: &SignedUseInputs<'_>,
    ) -> Result<&Classification, RuntimeError> {
        self.binding.authority.check(signed)?;
        self.binding.check_active()?;
        Ok(&self.classification)
    }
}
