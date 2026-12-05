//! Fixed-input fixture for testing the selected worker through downstream SDKs.
//!
//! This feature is disabled by default. It neither admits a model nor accepts
//! message content or paths from callers. Its output is synthetic and must
//! never be presented as a classification of a real message.

use super::*;
use crate::classifier::security::{SecurityCalibration, SecurityHead, Specialist};
use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
use crate::inference::{FinishReason, Generation};
use serde_json::json;
use sha2::{Digest, Sha256};

// Test fixtures have their own bounded budget and cannot reserve real sessions.
static FIXTURE_BUDGET: OnceLock<Arc<Budget>> = OnceLock::new();

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn prompt() -> Result<Arc<classifier::EvaluatedPrompt>, RuntimeError> {
    let bytes = serde_json::to_vec(&json!({
        "schema":"fdec-mlx-classifier-inference/v1", "training_prompt_sha256":"a".repeat(64),
        "system":"Synthetic system.", "message_encoding":"system-then-user-canonical-subject-body-json/v1",
        "chat_template_options":{"tokenize":true,"return_dict":false,"add_generation_prompt":true,"enable_thinking":false},
        "model_id":"Qwen/Qwen3-0.6B", "model_revision":"c1899de289a04d12100db370d81485cdf75e47ca",
        "max_prompt_tokens":2048,"max_new_tokens":512,"decoding":"greedy-stop-strict-classification-json/v1"
    })).map_err(|_| RuntimeError::Unavailable)?;
    classifier::EvaluatedPrompt::from_json(&bytes, &digest(&bytes))
        .map(Arc::new)
        .map_err(|_| RuntimeError::Unavailable)
}

fn head(
    bias: f32,
    target: Specialist,
) -> Result<(SecurityHead, SecurityCalibration), RuntimeError> {
    let header = serde_json::to_vec(&json!({"__metadata__":null,
        "bias":{"dtype":"F32","shape":[1],"data_offsets":[0,4]},
        "weight":{"dtype":"F32","shape":[1,1024],"data_offsets":[4,4100]}}))
    .map_err(|_| RuntimeError::Unavailable)?;
    let mut bytes = (header.len() as u64).to_le_bytes().to_vec();
    bytes.extend(header);
    bytes.extend(bias.to_le_bytes());
    bytes.extend([0u8; 4096]);
    let head_digest = digest(&bytes);
    let head = SecurityHead::from_safetensors(&bytes, &head_digest)
        .map_err(|_| RuntimeError::Unavailable)?;
    let key = match target {
        Specialist::Spam => "security:spam",
        Specialist::Phishing => "security:phishing",
    };
    let calibration = serde_json::to_vec(&json!({
        "schema":"fdec-margin-calibration/v1", "score_kind":"binary-logit-margin/v1",
        "probabilities_estimated":false, "fit_role":"validation-only",
        "model":{"id":"synthetic","revision":"synthetic","sha256":head_digest},
        "min_class_support":20,"min_tail_support":20,"policies":{"und":{(key):{
            "status":"supported","reason":"empirical_tails","minimum":-3.0,"maximum":3.0,
            "negative_cut":-1.0,"positive_cut":1.0,"threshold":0.0,
            "negative_support":30,"positive_support":30,"unmeasured_validation_rows":0
        }}}
    }))
    .map_err(|_| RuntimeError::Unavailable)?;
    let band =
        SecurityCalibration::from_json(&calibration, &digest(&calibration), &head, target, "und")
            .map_err(|_| RuntimeError::Unavailable)?;
    Ok((head, band))
}

struct FixtureModel {
    role: u8,
    blocked: bool,
    started: Arc<AtomicBool>,
}

impl Model for FixtureModel {
    fn validate_untrusted_span(
        &mut self,
        input: &str,
        span: std::ops::Range<usize>,
        _: crate::inference::GuardPurpose,
        control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        crate::inference::synthetic_span_guard(input, span, control)
    }
    fn effective_device(&self) -> Device {
        Device::Cpu
    }
    fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
        Ok(vec![1])
    }
    fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
        Err(InferenceError::BackendUnavailable)
    }
    fn generate_controlled(
        &mut self,
        _: &str,
        _: u32,
        control: &Control,
    ) -> Result<Generation, InferenceError> {
        self.started.store(true, Ordering::Release);
        if self.blocked {
            loop {
                if control.should_stop() {
                    return Err(InferenceError::Cancelled);
                }
                thread::sleep(Duration::from_millis(2));
            }
        }
        let output = if self.role == 1 {
            br#"{"schema_version":"1","status":"classified","topics":["finance"],"priority":"low","security":{"spam":"unknown","phishing":"unknown","malware":"unknown"},"suggested_action":"archive"}"#.as_slice()
        } else {
            br#"{"schema_version":"1","status":"classified","topics":["work"],"priority":"urgent","security":{"spam":"unknown","phishing":"unknown","malware":"unknown"},"suggested_action":"reply"}"#.as_slice()
        };
        Ok(Generation {
            bytes: output.to_vec(),
            finish_reason: FinishReason::EndOfSequence,
        })
    }
    fn security_features(
        &mut self,
        _: &str,
        control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        if control.should_stop() {
            return Err(InferenceError::Cancelled);
        }
        Ok(vec![0.0; 1024])
    }
}

/// Owns the fixture worker and its one fixed-input request until completion.
pub struct SyntheticSelectedRequest {
    runtime: SelectedRuntime,
    request: SelectedRequest,
    started: Arc<AtomicBool>,
}

/// A test worker that can submit only the fixed built-in synthetic message.
/// It does not expose its underlying runtime or accept caller message text.
pub struct SyntheticSelectedSession {
    runtime: SelectedRuntime,
    started: Arc<AtomicBool>,
}

impl SyntheticSelectedSession {
    pub fn started_handle(&self) -> SyntheticStartedHandle {
        SyntheticStartedHandle(Arc::clone(&self.started))
    }

    pub fn submit(&self, settings: Settings) -> Result<SelectedRequest, RuntimeError> {
        let email = from_fields(
            "Synthetic subject",
            "Synthetic body",
            BodyFormat::Plain,
            EmailLimits::default(),
        )
        .map_err(|_| RuntimeError::InputRejected)?;
        self.runtime.submit(email, settings)
    }
}

/// A read-only signal that can outlive movement of the request to its waiter.
#[derive(Clone)]
pub struct SyntheticStartedHandle(Arc<AtomicBool>);

impl SyntheticStartedHandle {
    pub fn started(&self) -> bool {
        self.0.load(Ordering::Acquire)
    }
}

impl SyntheticSelectedRequest {
    pub fn cancellation_handle(&self) -> SelectedCancellationHandle {
        self.request.cancellation_handle()
    }
    /// Obtain the synthetic generation-entry signal before moving the request.
    pub fn started_handle(&self) -> SyntheticStartedHandle {
        SyntheticStartedHandle(Arc::clone(&self.started))
    }
    pub fn wait_classification(self) -> Result<Classification, RuntimeError> {
        let Self {
            runtime, request, ..
        } = self;
        let result = request.wait_classification();
        drop(runtime);
        result
    }
}

fn components(blocked: bool, started: Arc<AtomicBool>) -> Result<Components, RuntimeError> {
    let prompt = prompt()?;
    let (spam_head, spam_calibration) = head(2.0, Specialist::Spam)?;
    let (phishing_head, phishing_calibration) = head(-2.0, Specialist::Phishing)?;
    Ok(Components {
        provider_833: Some(Box::new(FixtureModel {
            role: 1,
            blocked,
            started: Arc::clone(&started),
        })),
        provider_1234: Some(Box::new(FixtureModel {
            role: 2,
            blocked: false,
            started: Arc::clone(&started),
        })),
        base_encoder: Some(Box::new(FixtureModel {
            role: 3,
            blocked: false,
            started,
        })),
        prompt_833: Arc::clone(&prompt),
        prompt_1234: prompt,
        #[cfg(any(target_os = "linux", windows))]
        _preparation_slot: None,
        security: SecuritySource::Owned {
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
        },
    })
}

/// Start an isolated fixed-message test worker. `blocked` exercises cancellation.
pub fn session(blocked: bool) -> Result<SyntheticSelectedSession, RuntimeError> {
    session_with_binding(blocked, None)
}

/// A fixed-message fixture carrying preliminary identities for SDK boundary tests.
/// The fixture does not establish that its synthetic components match those
/// identities and must never be treated as an admitted model.
pub fn bound_session(
    blocked: bool,
    binding: SelectedExecutionBinding,
) -> Result<SyntheticSelectedSession, RuntimeError> {
    session_with_binding(blocked, Some(Arc::new(binding)))
}

/// Fixed-input fixture with a profile-bound synthetic worker, never admission.
pub fn bound_session_with_profile(
    blocked: bool,
    mut binding: SelectedExecutionBinding,
    profile: SelectedModelProfile,
) -> Result<SyntheticSelectedSession, RuntimeError> {
    binding.profile = profile;
    session_with_profile(blocked, Some(Arc::new(binding)), profile)
}

fn session_with_binding(
    blocked: bool,
    binding: Option<Arc<SelectedExecutionBinding>>,
) -> Result<SyntheticSelectedSession, RuntimeError> {
    session_with_profile(blocked, binding, SelectedModelProfile::FULL)
}

fn session_with_profile(
    blocked: bool,
    binding: Option<Arc<SelectedExecutionBinding>>,
    profile: SelectedModelProfile,
) -> Result<SyntheticSelectedSession, RuntimeError> {
    let started = Arc::new(AtomicBool::new(false));
    let worker_started = Arc::clone(&started);
    let factory = move |_: &AtomicBool| {
        let mut selected =
            components(blocked, worker_started).map_err(|_| InferenceError::BackendUnavailable)?;
        if !profile.provider_833() {
            selected.provider_833 = None;
        }
        if !profile.provider_1234() {
            selected.provider_1234 = None;
        }
        if !profile.base_encoder() {
            selected.base_encoder = None;
        }
        Ok(selected)
    };
    let config = Configuration {
        context_tokens: 4096,
        ..Configuration::default()
    };
    let limits = Limits::new(1, Duration::from_secs(3), Duration::from_secs(3))?;
    let budget = FIXTURE_BUDGET
        .get_or_init(|| Arc::new(Budget::default()))
        .clone();
    let runtime = match (profile == SelectedModelProfile::FULL, binding) {
        (true, Some(binding)) => SelectedRuntime::start_inner_bound(
            move || factory(&AtomicBool::new(false)),
            config,
            limits,
            budget,
            Some(binding),
        )?,
        (true, None) => SelectedRuntime::start_inner(
            move || factory(&AtomicBool::new(false)),
            config,
            limits,
            budget,
        )?,
        (false, binding) => SelectedRuntime::start_inner_bound_controlled_with_profile(
            factory, config, limits, budget, binding, profile,
        )?,
    };
    Ok(SyntheticSelectedSession { runtime, started })
}

/// Start one fixed synthetic request. `blocked` exercises cooperative cancellation.
pub fn request(blocked: bool) -> Result<SyntheticSelectedRequest, RuntimeError> {
    let session = session(blocked)?;
    let settings = Settings::new(1).map_err(|_| RuntimeError::InvalidLimits)?;
    let request = session.submit(settings)?;
    let SyntheticSelectedSession { runtime, started } = session;
    Ok(SyntheticSelectedRequest {
        runtime,
        request,
        started,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::schema::{Assessment, Priority, SuggestedAction, Topic};

    #[test]
    fn fixture_runs_the_selected_route_and_cancels() {
        let result = request(false).unwrap().wait_classification().unwrap();
        assert_eq!(result.topics, vec![Topic::Finance]);
        assert_eq!(result.priority, Priority::Urgent);
        assert_eq!(result.suggested_action, SuggestedAction::Reply);
        assert_eq!(result.security.spam, Assessment::Flagged);
        assert_eq!(result.security.phishing, Assessment::Clear);
        // Shutdown is cooperative; the worker releases its permits after exit.
        let deadline = Instant::now() + Duration::from_secs(3);
        while FIXTURE_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0 {
            assert!(Instant::now() < deadline);
            thread::sleep(Duration::from_millis(2));
        }
        let blocked = request(true).unwrap();
        let started = blocked.started_handle();
        let cancellation = blocked.cancellation_handle();
        let waiter = thread::spawn(move || blocked.wait_classification());
        let deadline = Instant::now() + Duration::from_secs(2);
        while !started.started() {
            assert!(Instant::now() < deadline);
            thread::sleep(Duration::from_millis(2));
        }
        cancellation.cancel();
        assert!(matches!(
            waiter.join().unwrap(),
            Err(RuntimeError::Cancelled)
        ));
    }
}
