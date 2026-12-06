use super::*;
use crate::email::{BodyFormat, Limits, from_fields};
use crate::inference::Device;
use serde_json::{Value, json};
use std::time::{Duration, Instant};

struct Encoder {
    seen: Option<String>,
    result: Result<Vec<f32>, InferenceError>,
}
impl Model for Encoder {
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
        unreachable!()
    }
    fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
        unreachable!()
    }
    fn security_features(&mut self, input: &str, _: &Control) -> Result<Vec<f32>, InferenceError> {
        self.seen = Some(input.to_owned());
        self.result.clone()
    }
}

#[test]
fn canonical_security_input_preserves_quote_markers() {
    let control = Control::new(Instant::now() + Duration::from_secs(30));
    let email = from_fields(
        "Re: > earlier",
        "> quoted message",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let mut encoder = Encoder {
        seen: None,
        result: Ok(vec![0.5; FEATURES]),
    };
    assert!(extract_features(&mut encoder, &email, &control).is_ok());
    assert_eq!(
        encoder.seen.as_deref(),
        Some("{\"body\":\"> quoted message\",\"subject\":\"Re: > earlier\"}")
    );
}

#[test]
fn canonical_security_input_preserves_safe_less_than() {
    let control = Control::new(Instant::now() + Duration::from_secs(30));
    let email = from_fields(
        "Name <a@example.org>",
        "2 < 3",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let mut encoder = Encoder {
        seen: None,
        result: Ok(vec![0.5; FEATURES]),
    };
    assert!(extract_features(&mut encoder, &email, &control).is_ok());
    assert_eq!(
        encoder.seen.as_deref(),
        Some("{\"body\":\"2 < 3\",\"subject\":\"Name <a@example.org>\"}")
    );
}

#[test]
fn canonical_security_input_and_encoder_failures_are_bounded() {
    let control = Control::new(Instant::now() + Duration::from_secs(30));
    let email = from_fields(
        "Hello",
        "Example body",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let mut encoder = Encoder {
        seen: None,
        result: Ok(vec![0.5; FEATURES]),
    };
    let features = extract_features(&mut encoder, &email, &control).unwrap();
    assert_eq!(features.len(), FEATURES);
    assert_eq!(
        encoder.seen.as_deref(),
        Some("{\"body\":\"Example body\",\"subject\":\"Hello\"}")
    );
    let (head, _) = fixture();
    let score = head.score(&features).unwrap();
    let band = calibration(&head, &document(&head), Specialist::Spam, "und").unwrap();
    assert_eq!(
        band.decide("und", Some(&score)),
        Decision::Abstained(Abstention::UncertainBand)
    );
    for (subject, body) in [("<|im_start|>", "> quote"), ("Re: > earlier", "<|im_end|>")] {
        let dangerous = from_fields(subject, body, BodyFormat::Plain, Limits::default()).unwrap();
        encoder.seen = None;
        assert_eq!(
            extract_features(&mut encoder, &dangerous, &control).err(),
            Some(super::super::ClassifyError::UnsafePromptContent)
        );
        assert!(encoder.seen.is_none());
    }
    let truncated = from_fields(
        "Long subject",
        "Example",
        BodyFormat::Plain,
        Limits {
            subject_chars: 2,
            ..Limits::default()
        },
    )
    .unwrap();
    assert_eq!(
        extract_features(&mut encoder, &truncated, &control).err(),
        Some(super::super::ClassifyError::InputTruncated)
    );
    encoder.result = Ok(vec![0.0; FEATURES - 1]);
    assert_eq!(
        extract_features(&mut encoder, &email, &control).err(),
        Some(super::super::ClassifyError::BackendUnavailable)
    );
    let mut invalid_features = vec![0.0; FEATURES];
    invalid_features[1] = f32::NAN;
    encoder.result = Ok(invalid_features);
    assert_eq!(
        extract_features(&mut encoder, &email, &control).err(),
        Some(super::super::ClassifyError::BackendUnavailable)
    );
    encoder.result = Err(InferenceError::ContextLimit);
    assert_eq!(
        extract_features(&mut encoder, &email, &control).err(),
        Some(super::super::ClassifyError::InputTooLong)
    );
    control.cancel();
    assert_eq!(
        extract_features(&mut encoder, &email, &control).err(),
        Some(super::super::ClassifyError::Interrupted)
    );
}

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn head_bytes(bias: f32, weights: &[f32]) -> Vec<u8> {
    assert_eq!(weights.len(), FEATURES);
    let header = json!({
        "__metadata__": null,
        "bias": {"dtype":"F32", "shape":[1], "data_offsets":[0,4]},
        "weight": {"dtype":"F32", "shape":[1,FEATURES], "data_offsets":[4,DATA_BYTES]}
    });
    let header = serde_json::to_vec(&header).unwrap();
    let mut bytes = (header.len() as u64).to_le_bytes().to_vec();
    bytes.extend(header);
    bytes.extend(bias.to_le_bytes());
    for value in weights {
        bytes.extend(value.to_le_bytes());
    }
    bytes
}

fn fixture() -> (SecurityHead, Vec<f32>) {
    let mut weights = vec![0.0; FEATURES];
    weights[0] = 2.0;
    weights[1] = -4.0;
    weights[1023] = 0.5;
    let bytes = head_bytes(1.0, &weights);
    let head = SecurityHead::from_safetensors(&bytes, &hash(&bytes)).unwrap();
    let mut features = vec![0.0; FEATURES];
    features[0] = 1.5;
    features[1] = 0.5;
    features[1023] = 2.0;
    (head, features)
}

fn document(head: &SecurityHead) -> Value {
    json!({
        "schema":"fdec-margin-calibration/v1", "score_kind":"binary-logit-margin/v1",
        "probabilities_estimated":false, "fit_role":"validation-only",
        "model":{"id":"synthetic", "revision":"synthetic", "sha256":head.digest},
        "min_class_support":20, "min_tail_support":20,
        "policies":{"und":{"security:spam":{
            "status":"supported", "reason":"empirical_tails", "minimum":-4.0,
            "maximum":4.0, "negative_cut":-1.0, "positive_cut":3.0,
            "threshold":0.0, "negative_support":40, "positive_support":40,
            "unmeasured_validation_rows":0
        }}}
    })
}

fn calibration(
    head: &SecurityHead,
    doc: &Value,
    target: Specialist,
    language: &str,
) -> Result<SecurityCalibration, SecurityError> {
    let bytes = serde_json::to_vec(doc).unwrap();
    SecurityCalibration::from_json(&bytes, &hash(&bytes), head, target, language)
}

#[test]
fn synthetic_head_score_and_calibration_match_exact_arithmetic() {
    let (head, features) = fixture();
    // Independent hand calculation: 2*1.5 - 4*0.5 + 0.5*2 + 1 = 3.
    let score = head.score(&features).unwrap();
    assert_eq!(score.value, 3.0);
    let band = calibration(&head, &document(&head), Specialist::Spam, "und").unwrap();
    assert_eq!(band.decide("und", Some(&score)), Decision::Flagged);
    let mut one_sided = document(&head);
    one_sided["policies"]["und"]["security:spam"]["positive_cut"] = Value::Null;
    let one_sided = calibration(&head, &one_sided, Specialist::Spam, "und").unwrap();
    assert_eq!(
        one_sided.decide("und", Some(&score)),
        Decision::Abstained(Abstention::UncertainBand)
    );
    assert_eq!(
        band.decide("de", Some(&score)),
        Decision::Abstained(Abstention::Unsupported)
    );
    assert_eq!(
        band.decide("und", None),
        Decision::Abstained(Abstention::Unmeasured)
    );
    let mut uncertain = features.clone();
    uncertain[0] = 0.5;
    let score = head.score(&uncertain).unwrap();
    assert_eq!(
        band.decide("und", Some(&score)),
        Decision::Abstained(Abstention::UncertainBand)
    );
    let mut out_of_range = features.clone();
    out_of_range[0] = 10.0;
    let score = head.score(&out_of_range).unwrap();
    assert_eq!(
        band.decide("und", Some(&score)),
        Decision::Abstained(Abstention::OutsideValidationRange)
    );
    let unsupported = calibration(&head, &document(&head), Specialist::Phishing, "und").unwrap();
    assert_eq!(
        unsupported.decide("und", Some(&score)),
        Decision::Abstained(Abstention::Unsupported)
    );
}

#[test]
fn synthetic_dense_head_matches_pytorch_cpu_reference() {
    // Independent PyTorch 2.15 float32 linear() reference: 30.77294921875.
    let weights: Vec<f32> = (0..FEATURES)
        .map(|i| (((i * 37) % 201) as i32 - 100) as f32 / 128.0)
        .collect();
    let features: Vec<f32> = (0..FEATURES)
        .map(|i| (((i * 71) % 257) as i32 - 128) as f32 / 64.0)
        .collect();
    let bytes = head_bytes(0.125, &weights);
    let head = SecurityHead::from_safetensors(&bytes, &hash(&bytes)).unwrap();
    assert!((head.score(&features).unwrap().value - 30.772_95).abs() < 0.000_02);
}

#[test]
fn malformed_head_and_invalid_features_fail_closed() {
    let (head, features) = fixture();
    assert!(matches!(
        head.score(&features[..1023]),
        Err(SecurityError::InvalidFeatures)
    ));
    let mut bad = features.clone();
    bad[0] = f32::NAN;
    assert!(matches!(
        head.score(&bad),
        Err(SecurityError::InvalidFeatures)
    ));
    bad[0] = f32::MAX;
    assert!(matches!(
        head.score(&bad),
        Err(SecurityError::InvalidFeatures)
    ));
    let mut weights = vec![0.0; FEATURES];
    weights[0] = f32::INFINITY;
    let invalid = head_bytes(0.0, &weights);
    assert!(SecurityHead::from_safetensors(&invalid, &hash(&invalid)).is_err());
    let bytes = head_bytes(0.0, &vec![0.0; FEATURES]);
    assert!(SecurityHead::from_safetensors(&bytes, &"0".repeat(64)).is_err());
    let mut truncated = bytes.clone();
    truncated.pop();
    assert!(SecurityHead::from_safetensors(&truncated, &hash(&truncated)).is_err());
    let mut huge_header = bytes.clone();
    huge_header[..8].copy_from_slice(&u64::MAX.to_le_bytes());
    assert!(SecurityHead::from_safetensors(&huge_header, &hash(&huge_header)).is_err());
    let mut wrong_dtype = bytes.clone();
    let index = wrong_dtype.windows(3).position(|w| w == b"F32").unwrap();
    wrong_dtype[index..index + 3].copy_from_slice(b"F16");
    assert!(SecurityHead::from_safetensors(&wrong_dtype, &hash(&wrong_dtype)).is_err());
    let mut duplicate = bytes.clone();
    let len = u64::from_le_bytes(duplicate[..8].try_into().unwrap()) as usize;
    let header = String::from_utf8(duplicate[8..8 + len].to_vec()).unwrap();
    let new_header = header.replacen('{', "{\"bias\":null,", 1);
    let mut amended = (new_header.len() as u64).to_le_bytes().to_vec();
    amended.extend(new_header.as_bytes());
    amended.extend(&duplicate[8 + len..]);
    duplicate = amended;
    assert!(SecurityHead::from_safetensors(&duplicate, &hash(&duplicate)).is_err());
}

#[test]
fn wrong_head_tampering_duplicate_policy_and_invalid_band_do_not_classify() {
    let (head, features) = fixture();
    let doc = document(&head);
    let bytes = serde_json::to_vec(&doc).unwrap();
    assert!(
        SecurityCalibration::from_json(&bytes, &"0".repeat(64), &head, Specialist::Spam, "und")
            .is_err()
    );
    let mut wrong = document(&head);
    wrong["model"]["sha256"] = json!("0".repeat(64));
    assert!(calibration(&head, &wrong, Specialist::Spam, "und").is_err());
    let mut invalid = document(&head);
    invalid["policies"]["und"]["security:spam"]["negative_cut"] = json!(3.0);
    assert!(calibration(&head, &invalid, Specialist::Spam, "und").is_err());
    invalid = document(&head);
    invalid["probabilities_estimated"] = json!(true);
    assert!(calibration(&head, &invalid, Specialist::Spam, "und").is_err());
    let duplicate = String::from_utf8(bytes)
        .unwrap()
        .replacen("\"und\":", "\"und\":{},\"und\":", 1)
        .into_bytes();
    assert!(
        SecurityCalibration::from_json(
            &duplicate,
            &hash(&duplicate),
            &head,
            Specialist::Spam,
            "und"
        )
        .is_err()
    );
    let band = calibration(&head, &doc, Specialist::Spam, "und").unwrap();
    let other_bytes = head_bytes(2.0, &vec![0.0; FEATURES]);
    let other = SecurityHead::from_safetensors(&other_bytes, &hash(&other_bytes)).unwrap();
    let score = other.score(&features).unwrap();
    assert_eq!(
        band.decide("und", Some(&score)),
        Decision::Abstained(Abstention::Unsupported)
    );
}

#[test]
fn impossible_calibration_support_and_threshold_are_rejected() {
    let (head, _) = fixture();
    for (field, value) in [
        ("min_class_support", 1),
        ("min_tail_support", 1),
        ("min_tail_support", 100_001),
    ] {
        let mut doc = document(&head);
        doc[field] = json!(value);
        assert!(calibration(&head, &doc, Specialist::Spam, "und").is_err());
    }

    for (field, value) in [
        ("negative_support", json!(19)),
        ("positive_support", json!(19)),
        ("unmeasured_validation_rows", json!(100_000)),
        ("unmeasured_validation_rows", json!(u64::MAX)),
        ("threshold", json!(5.0)),
        ("threshold", json!(-5.0)),
    ] {
        let mut doc = document(&head);
        doc["policies"]["und"]["security:spam"][field] = value;
        assert!(calibration(&head, &doc, Specialist::Spam, "und").is_err());
    }

    let mut doc = document(&head);
    doc["min_tail_support"] = json!(41);
    assert!(calibration(&head, &doc, Specialist::Spam, "und").is_err());

    // Both classes meet min_class_support, but each present tail must also
    // have enough examples of its own class.
    doc["policies"]["und"]["security:spam"]["negative_support"] = json!(41);
    assert!(calibration(&head, &doc, Specialist::Spam, "und").is_err());
    doc["policies"]["und"]["security:spam"]["negative_support"] = json!(40);
    doc["policies"]["und"]["security:spam"]["positive_support"] = json!(41);
    assert!(calibration(&head, &doc, Specialist::Spam, "und").is_err());

    // Exactly enough examples is valid. A missing positive cut requires no
    // positive tail, even when that class has fewer than min_tail_support.
    doc["min_tail_support"] = json!(40);
    assert!(calibration(&head, &doc, Specialist::Spam, "und").is_ok());
    doc["min_tail_support"] = json!(41);
    doc["policies"]["und"]["security:spam"]["negative_support"] = json!(41);
    doc["policies"]["und"]["security:spam"]["positive_support"] = json!(40);
    doc["policies"]["und"]["security:spam"]["positive_cut"] = Value::Null;
    assert!(calibration(&head, &doc, Specialist::Spam, "und").is_ok());
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum SecurityStep {
    Guard,
    Features,
}

struct StrictEncoder {
    fail_at: SecurityStep,
    error: InferenceError,
    cancel: bool,
    expire: bool,
    fail: bool,
    calls: Vec<SecurityStep>,
}
impl StrictEncoder {
    fn step(&mut self, step: SecurityStep, control: &Control) -> Result<(), InferenceError> {
        self.calls.push(step);
        if self.fail_at == step {
            if self.cancel {
                control.cancel();
            }
            if self.expire {
                while !control.is_expired() {
                    std::thread::yield_now();
                }
            }
            if self.fail {
                return Err(self.error);
            }
        }
        Ok(())
    }
}
impl Model for StrictEncoder {
    fn effective_device(&self) -> Device {
        Device::Cpu
    }
    fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
        unreachable!()
    }
    fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
        unreachable!()
    }
    fn validate_untrusted_span(
        &mut self,
        _: &str,
        _: std::ops::Range<usize>,
        _: crate::inference::GuardPurpose,
        control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        self.step(SecurityStep::Guard, control.unwrap())
    }
    fn security_features(
        &mut self,
        _: &str,
        control: &Control,
    ) -> Result<Vec<f32>, InferenceError> {
        self.step(SecurityStep::Features, control)?;
        Ok(vec![0.5; FEATURES])
    }
}
fn strict_encoder(fail_at: SecurityStep, error: InferenceError) -> StrictEncoder {
    StrictEncoder {
        fail_at,
        error,
        cancel: false,
        expire: false,
        fail: true,
        calls: Vec::new(),
    }
}

#[test]
fn strict_security_context_distinguishes_native_errors_and_stops() {
    use crate::classifier::{ClassifyError, StrictClassifyError};
    let email = from_fields("fixture", "body", BodyFormat::Plain, Limits::default()).unwrap();
    for (step, calls) in [(SecurityStep::Guard, 1), (SecurityStep::Features, 2)] {
        let control = Control::new(Instant::now() + Duration::from_secs(30));
        let mut model = strict_encoder(step, InferenceError::ContextLimit);
        assert_eq!(
            extract_features_strict(&mut model, &email, &control).err(),
            Some(StrictClassifyError::NativeContextLimit)
        );
        assert_eq!(model.calls.len(), calls);
        let mut legacy = strict_encoder(step, InferenceError::ContextLimit);
        assert_eq!(
            extract_features(&mut legacy, &email, &control).err(),
            Some(ClassifyError::InputTooLong)
        );
        for (error, expected) in [
            (
                InferenceError::InvalidInput,
                if step == SecurityStep::Guard {
                    ClassifyError::UnsafePromptContent
                } else {
                    ClassifyError::InputTooLong
                },
            ),
            (
                InferenceError::BackendUnavailable,
                ClassifyError::BackendUnavailable,
            ),
            (InferenceError::Cancelled, ClassifyError::Interrupted),
        ] {
            let mut model = strict_encoder(step, error);
            assert_eq!(
                extract_features_strict(&mut model, &email, &control).err(),
                Some(StrictClassifyError::Other(expected))
            );
        }
        let cancel = Control::new(Instant::now() + Duration::from_secs(30));
        let mut model = strict_encoder(step, InferenceError::ContextLimit);
        model.cancel = true;
        assert_eq!(
            extract_features_strict(&mut model, &email, &cancel).err(),
            Some(StrictClassifyError::Other(ClassifyError::Interrupted))
        );
        assert_eq!(model.calls.len(), calls);
        let deadline = Control::new(Instant::now() + Duration::from_secs(1));
        let mut model = strict_encoder(step, InferenceError::ContextLimit);
        model.expire = true;
        assert_eq!(
            extract_features_strict(&mut model, &email, &deadline).err(),
            Some(StrictClassifyError::Other(ClassifyError::Interrupted))
        );
        assert_eq!(model.calls.len(), calls);
    }
    let control = Control::new(Instant::now() + Duration::from_secs(30));
    let mut model = strict_encoder(SecurityStep::Guard, InferenceError::ContextLimit);
    model.fail = false;
    assert_eq!(
        extract_features_strict(&mut model, &email, &control).unwrap(),
        vec![0.5; FEATURES]
    );
    let mut legacy = strict_encoder(SecurityStep::Guard, InferenceError::ContextLimit);
    legacy.fail = false;
    assert_eq!(
        extract_features(&mut legacy, &email, &control).unwrap(),
        vec![0.5; FEATURES]
    );
    let oversized = from_fields(
        "fixture",
        &"x".repeat(super::super::MAX_BYTES + 1),
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let mut model = strict_encoder(SecurityStep::Guard, InferenceError::ContextLimit);
    assert_eq!(
        extract_features_strict(&mut model, &oversized, &control).err(),
        Some(StrictClassifyError::Other(ClassifyError::InputTooLong))
    );
    assert!(model.calls.is_empty());
}
