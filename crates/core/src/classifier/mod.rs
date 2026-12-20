//! Bounded advisory classification. Neither predictions nor suggestions execute actions.
use crate::email::PreparedEmail;
use crate::inference::{Control, FinishReason, InferenceError, Model};
use crate::schema::{
    Assessment, Classification, Priority, SchemaVersion, Security, Status, SuggestedAction, Topic,
    calibration::{Decision, unassessed_result},
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::fmt;

pub mod security;

const MAX_BYTES: usize = 16 * 1024;
const MAX_INPUT_TOKENS: usize = 2048;
const MAX_NEW_TOKENS: u32 = 512;
// Kept in the training source so the deployed prompt cannot silently drift.
const TRAINING_PROMPT: &str = include_str!("../../../../training/baseline/prompt.py");

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ClassifyError {
    InvalidSettings,
    InputTruncated,
    InputTooLong,
    UnsafePromptContent,
    BackendUnavailable,
    Interrupted,
}
impl fmt::Display for ClassifyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidSettings => "invalid classifier settings",
            Self::InputTruncated => "email was truncated",
            Self::InputTooLong => "email exceeds classifier input limit",
            Self::UnsafePromptContent => "email contains unsupported prompt markers",
            Self::BackendUnavailable => "classifier backend unavailable",
            Self::Interrupted => "classification interrupted",
        })
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct ChatOptions {
    tokenize: bool,
    return_dict: bool,
    add_generation_prompt: bool,
    enable_thinking: bool,
}

/// A checked producer-format prompt descriptor, not model or data admission.
/// The caller must obtain its digest from the admitted package and bind that
/// package to the actual model. This type does not establish either fact.
pub struct EvaluatedPrompt {
    descriptor: PromptDescriptor,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct PromptDescriptor {
    schema: String,
    training_prompt_sha256: String,
    system: String,
    message_encoding: String,
    chat_template_options: ChatOptions,
    model_id: String,
    model_revision: String,
    max_prompt_tokens: usize,
    max_new_tokens: u32,
    decoding: String,
}

impl EvaluatedPrompt {
    /// Validate both the descriptor and the producer's canonical JSON digest.
    /// A matching digest does not establish the authority of its source.
    pub fn from_json(bytes: &[u8], expected_sha256: &str) -> Result<Self, ClassifyError> {
        if bytes.len() > MAX_BYTES || !is_hash(expected_sha256) {
            return Err(ClassifyError::InvalidSettings);
        }
        let value: PromptDescriptor =
            serde_json::from_slice(bytes).map_err(|_| ClassifyError::InvalidSettings)?;
        let options = &value.chat_template_options;
        if value.schema != "fdec-mlx-classifier-inference/v1"
            || !is_hash(&value.training_prompt_sha256)
            || value.system.is_empty()
            || value.system.len() > MAX_BYTES / 2
            || value.system.contains(['<', '>'])
            || value.message_encoding != "system-then-user-canonical-subject-body-json/v1"
            || !options.tokenize
            || options.return_dict
            || !options.add_generation_prompt
            || options.enable_thinking
            || value.model_id != "Qwen/Qwen3-0.6B"
            || value.model_revision != "c1899de289a04d12100db370d81485cdf75e47ca"
            || !(1..=MAX_INPUT_TOKENS).contains(&value.max_prompt_tokens)
            || value.max_new_tokens != MAX_NEW_TOKENS
            || value.decoding != "greedy-stop-strict-classification-json/v1"
        {
            return Err(ClassifyError::InvalidSettings);
        }
        // A JSON object gives the same sorted-key representation as the producer.
        let canonical = serde_json::to_value(&value)
            .and_then(|v| serde_json::to_vec(&v))
            .map_err(|_| ClassifyError::InvalidSettings)?;
        if format!("{:x}", Sha256::digest(canonical)) != expected_sha256 {
            return Err(ClassifyError::InvalidSettings);
        }
        Ok(Self { descriptor: value })
    }
}

fn is_hash(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c))
}

impl std::error::Error for ClassifyError {}

#[derive(Clone, Copy)]
pub struct Settings {
    attempts: u8,
}
impl Settings {
    pub fn new(attempts: u8) -> Result<Self, ClassifyError> {
        if !(1..=3).contains(&attempts) {
            return Err(ClassifyError::InvalidSettings);
        }
        Ok(Self { attempts })
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Origin {
    UncalibratedModel,
    SafeFallback,
}

/// No Debug: an output may indirectly reveal private message content.
pub struct Outcome {
    pub classification: Classification,
    pub origin: Origin,
    pub attempts: u8,
}

/// General fields only, before independently verified security assessments.
/// This is deliberately not a version-1 classification or model admission.
///
/// ```compile_fail
/// fn security(fields: &fdemailclassifier_core::classifier::SelectedGeneralFields) {
///     let _ = &fields.security;
/// }
/// ```
pub struct SelectedGeneralFields {
    topics: Vec<Topic>,
    priority: Priority,
    suggested_action: SuggestedAction,
}

impl SelectedGeneralFields {
    /// Internal representation when no general provider was selected.
    pub(crate) fn unavailable() -> Self {
        Self {
            topics: Vec::new(),
            priority: Priority::Unknown,
            suggested_action: SuggestedAction::Review,
        }
    }

    #[cfg(any(target_os = "linux", windows))]
    pub(crate) fn topics_only(outcome: Outcome) -> Self {
        Self::from_topics(outcome.classification.topics)
    }

    #[cfg(any(target_os = "linux", windows))]
    pub(crate) fn from_topics(topics: Vec<Topic>) -> Self {
        Self {
            topics,
            ..Self::unavailable()
        }
    }

    pub fn topics(&self) -> &[Topic] {
        &self.topics
    }

    pub fn priority(&self) -> Priority {
        self.priority
    }

    pub fn suggested_action(&self) -> SuggestedAction {
        self.suggested_action
    }
}

/// Compose the successful general route recorded in the selected model bundle:
/// topics from provider `833_step650`, and priority/action from `1234_step960`.
/// The caller must independently bind these outputs to the correct admitted
/// providers and the same request. This does not perform that authentication.
///
/// Both complete classified outputs are required. The bundle permits fallback,
/// but its exact fallback implementation has not yet been qualified here.
/// Security fields are never taken from either general provider.
#[must_use]
pub fn compose_selected_general(
    provider_833: Option<&Outcome>,
    provider_1234: Option<&Outcome>,
) -> Option<SelectedGeneralFields> {
    let usable = |outcome: &Outcome| {
        outcome.origin == Origin::UncalibratedModel
            && (1..=3).contains(&outcome.attempts)
            && outcome.classification.status == Status::Classified
            && outcome.classification.validate().is_ok()
    };
    let topics = provider_833.filter(|outcome| usable(outcome))?;
    let primary = provider_1234.filter(|outcome| usable(outcome))?;
    Some(SelectedGeneralFields {
        topics: topics.classification.topics.clone(),
        priority: primary.classification.priority,
        suggested_action: primary.classification.suggested_action,
    })
}

/// Build an advisory v1 result from the selected route and specialist decisions.
/// Missing general fields cannot form a classified result; missing or abstained
/// specialist decisions remain unknown. Malware is not assessed by this route.
/// The caller must independently bind these values to one admitted model bundle
/// and request. This function grants no model authority or mailbox action.
#[must_use]
pub fn compose_selected_classification(
    general: Option<&SelectedGeneralFields>,
    spam: Option<Decision>,
    phishing: Option<Decision>,
) -> Option<Classification> {
    let general = general?;
    let assessment = |decision| match decision {
        Some(Decision::Clear) => Assessment::Clear,
        Some(Decision::Flagged) => Assessment::Flagged,
        None | Some(Decision::Abstained(_)) => Assessment::Unknown,
    };
    let result = Classification {
        schema_version: SchemaVersion::V1,
        status: Status::Classified,
        topics: general.topics.clone(),
        priority: general.priority,
        security: Security {
            spam: assessment(spam),
            phishing: assessment(phishing),
            malware: Assessment::Unknown,
        },
        suggested_action: general.suggested_action,
    };
    result.validate().ok()?;
    Some(result)
}

/// Compose a selected profile, retaining specialist assessments when there is
/// no general provider while never inventing topics or taking general security.
pub(crate) fn compose_selected_profile(
    general: Option<&SelectedGeneralFields>,
    spam: Option<Decision>,
    phishing: Option<Decision>,
) -> Option<Classification> {
    if let Some(fields) = general {
        return compose_selected_classification(Some(fields), spam, phishing);
    }
    let assessment = |decision| match decision {
        Some(Decision::Clear) => Assessment::Clear,
        Some(Decision::Flagged) => Assessment::Flagged,
        None | Some(Decision::Abstained(_)) => Assessment::Unknown,
    };
    let mut result = unassessed_result();
    result.security.spam = assessment(spam);
    result.security.phishing = assessment(phishing);
    result.validate().ok()?;
    Some(result)
}

fn system() -> Option<&'static str> {
    TRAINING_PROMPT
        .split_once("SYSTEM = '''")?
        .1
        .split_once("'''")
        .map(|pair| pair.0)
}

fn prompt(email: &PreparedEmail) -> Result<String, ClassifyError> {
    if email.subject_truncated() || email.body_truncated() {
        return Err(ClassifyError::InputTruncated);
    }
    if email.subject().len().saturating_add(email.body().len()) > MAX_BYTES {
        return Err(ClassifyError::InputTooLong);
    }
    // Special-token markers in attacker-controlled email must not become chat roles.
    let encode = |s: &str| {
        serde_json::to_string(s)
            .expect("string serialization")
            .replace('<', "\\u003c")
            .replace('>', "\\u003e")
    };
    let system = system()
        .ok_or(ClassifyError::BackendUnavailable)?
        .replace("\r\n", "\n");
    let result = format!(
        "<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{{\"subject\": {}, \"body\": {}}}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n",
        encode(email.subject()),
        encode(email.body())
    );
    if result.len() > MAX_BYTES {
        return Err(ClassifyError::InputTooLong);
    }
    Ok(result)
}

fn evaluated_prompt(
    email: &PreparedEmail,
    contract: &EvaluatedPrompt,
) -> Result<(String, std::ops::Range<usize>), ClassifyError> {
    if email.subject_truncated() || email.body_truncated() {
        return Err(ClassifyError::InputTruncated);
    }
    if email.subject().len().saturating_add(email.body().len()) > MAX_BYTES {
        return Err(ClassifyError::InputTooLong);
    }
    let subject = serde_json::to_string(email.subject()).expect("string serialization");
    let body = serde_json::to_string(email.body()).expect("string serialization");
    let mut result = format!(
        "<|im_start|>system\n{}<|im_end|>\n<|im_start|>user\n",
        contract.descriptor.system
    );
    let start = result.len();
    result.push_str(&format!("{{\"body\":{body},\"subject\":{subject}}}"));
    let end = result.len();
    result.push_str("<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n");
    if result.len() > MAX_BYTES {
        return Err(ClassifyError::InputTooLong);
    }
    Ok((result, start..end))
}

fn guard_error(error: InferenceError) -> ClassifyError {
    match error {
        InferenceError::InvalidInput => ClassifyError::UnsafePromptContent,
        InferenceError::ContextLimit => ClassifyError::InputTooLong,
        InferenceError::Cancelled => ClassifyError::Interrupted,
        _ => ClassifyError::BackendUnavailable,
    }
}

/// Output is advisory and uncalibrated; callers must separately authorize any action.
pub fn classify(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, None, None)
}

/// Classify with cooperative cancellation. Unsupported models fail closed.
pub fn classify_controlled(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    control: &Control,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, Some(control), None)
}

/// Classify using a descriptor already bound by the caller to the admitted model.
/// This API does not itself admit models or authorize real-mail processing.
pub fn classify_evaluated(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    contract: &EvaluatedPrompt,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, None, Some(contract))
}

/// Controlled variant of [`classify_evaluated`].
pub fn classify_evaluated_controlled(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    contract: &EvaluatedPrompt,
    control: &Control,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, Some(control), Some(contract))
}

// This signal describes a failed native operation, not the cause of the
// overflow or authorization to retry. Security and worker transport must opt
// in separately; public error and fallback contracts remain unchanged.
#[allow(dead_code)]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum StrictClassifyError {
    NativeContextLimit,
    Other(ClassifyError),
}

impl From<ClassifyError> for StrictClassifyError {
    fn from(error: ClassifyError) -> Self {
        Self::Other(error)
    }
}

#[allow(dead_code)]
pub(crate) fn classify_evaluated_controlled_strict(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    contract: &EvaluatedPrompt,
    control: &Control,
) -> Result<Outcome, StrictClassifyError> {
    let result = classify_with_mode(model, email, settings, Some(control), Some(contract), true);
    if control.should_stop() {
        return Err(ClassifyError::Interrupted.into());
    }
    result
}

fn classify_inner(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    control: Option<&Control>,
    contract: Option<&EvaluatedPrompt>,
) -> Result<Outcome, ClassifyError> {
    match classify_with_mode(model, email, settings, control, contract, false) {
        Ok(result) => Ok(result),
        Err(StrictClassifyError::Other(error)) => Err(error),
        // The legacy mode never produces this variant.
        Err(StrictClassifyError::NativeContextLimit) => Err(ClassifyError::BackendUnavailable),
    }
}

fn classify_with_mode(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    control: Option<&Control>,
    contract: Option<&EvaluatedPrompt>,
    strict: bool,
) -> Result<Outcome, StrictClassifyError> {
    if control.is_some_and(Control::should_stop) {
        return Err(ClassifyError::Interrupted.into());
    }
    let prompt = match contract {
        Some(contract) => {
            let (prompt, span) = evaluated_prompt(email, contract)?;
            let checked = model.validate_untrusted_span(
                &prompt,
                span,
                crate::inference::GuardPurpose::EvaluatedGeneral,
                control,
            );
            if strict && control.is_some_and(Control::should_stop) {
                return Err(ClassifyError::Interrupted.into());
            }
            if strict && matches!(checked, Err(InferenceError::ContextLimit)) {
                return Err(StrictClassifyError::NativeContextLimit);
            }
            checked.map_err(guard_error)?;
            prompt
        }
        None => prompt(email)?,
    };
    let tokens = model.tokenize(&prompt);
    if strict && control.is_some_and(Control::should_stop) {
        return Err(ClassifyError::Interrupted.into());
    }
    if strict && matches!(tokens, Err(InferenceError::ContextLimit)) {
        return Err(StrictClassifyError::NativeContextLimit);
    }
    let tokens = tokens.map_err(|error| match error {
        InferenceError::ContextLimit | InferenceError::InvalidInput => ClassifyError::InputTooLong,
        _ => ClassifyError::BackendUnavailable,
    })?;
    if tokens.len() > contract.map_or(MAX_INPUT_TOKENS, |c| c.descriptor.max_prompt_tokens) {
        return Err(ClassifyError::InputTooLong.into());
    }
    for attempt in 1..=settings.attempts {
        if control.is_some_and(Control::should_stop) {
            return Err(ClassifyError::Interrupted.into());
        }
        let output = match control {
            Some(c) => model.generate_controlled(&prompt, MAX_NEW_TOKENS, c),
            None => model.generate_checked(&prompt, MAX_NEW_TOKENS),
        };
        if control.is_some_and(Control::should_stop) {
            return Err(ClassifyError::Interrupted.into());
        }
        match output {
            Err(InferenceError::ContextLimit) if strict => {
                return Err(StrictClassifyError::NativeContextLimit);
            }
            Ok(output)
                if output.finish_reason == FinishReason::EndOfSequence
                    && output.bytes.len() <= MAX_BYTES =>
            {
                if let Ok(classification) = serde_json::from_slice::<Classification>(&output.bytes)
                {
                    return Ok(Outcome {
                        classification,
                        origin: Origin::UncalibratedModel,
                        attempts: attempt,
                    });
                }
            }
            Err(InferenceError::CompletionUnavailable) => {
                if control.is_some() {
                    return Err(ClassifyError::BackendUnavailable.into());
                }
                return Ok(Outcome {
                    classification: unassessed_result(),
                    origin: Origin::SafeFallback,
                    attempts: attempt,
                });
            }
            _ => {}
        }
    }
    Ok(Outcome {
        classification: unassessed_result(),
        origin: Origin::SafeFallback,
        attempts: settings.attempts,
    })
}

#[cfg(test)]
mod tests;
