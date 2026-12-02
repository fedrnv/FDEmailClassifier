//! Bounded advisory classification. Neither predictions nor suggestions execute actions.
use crate::email::PreparedEmail;
use crate::inference::{Control, FinishReason, InferenceError, Model};
use crate::schema::{Classification, calibration::unassessed_result};
use std::fmt;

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
    BackendUnavailable,
    Interrupted,
}
impl fmt::Display for ClassifyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidSettings => "invalid classifier settings",
            Self::InputTruncated => "email was truncated",
            Self::InputTooLong => "email exceeds classifier input limit",
            Self::BackendUnavailable => "classifier backend unavailable",
            Self::Interrupted => "classification interrupted",
        })
    }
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

/// Output is advisory and uncalibrated; callers must separately authorize any action.
pub fn classify(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, None)
}

/// Classify with cooperative cancellation. Unsupported models fail closed.
pub fn classify_controlled(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    control: &Control,
) -> Result<Outcome, ClassifyError> {
    classify_inner(model, email, settings, Some(control))
}

fn classify_inner(
    model: &mut dyn Model,
    email: &PreparedEmail,
    settings: Settings,
    control: Option<&Control>,
) -> Result<Outcome, ClassifyError> {
    if control.is_some_and(Control::should_stop) {
        return Err(ClassifyError::Interrupted);
    }
    let prompt = prompt(email)?;
    let tokens = model.tokenize(&prompt).map_err(|error| match error {
        InferenceError::ContextLimit | InferenceError::InvalidInput => ClassifyError::InputTooLong,
        _ => ClassifyError::BackendUnavailable,
    })?;
    if tokens.len() > MAX_INPUT_TOKENS {
        return Err(ClassifyError::InputTooLong);
    }
    for attempt in 1..=settings.attempts {
        if control.is_some_and(Control::should_stop) {
            return Err(ClassifyError::Interrupted);
        }
        let output = match control {
            Some(c) => model.generate_controlled(&prompt, MAX_NEW_TOKENS, c),
            None => model.generate_checked(&prompt, MAX_NEW_TOKENS),
        };
        if control.is_some_and(Control::should_stop) {
            return Err(ClassifyError::Interrupted);
        }
        match output {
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
                    return Err(ClassifyError::BackendUnavailable);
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
