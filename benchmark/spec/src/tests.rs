// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use super::*;
use serde_json::{Value, json};

const CORPUS: &[u8] = include_bytes!("../../fixtures/spec-v1/corpus.json");
const AUTHORITY: &[u8] = include_bytes!("../../fixtures/spec-v1/authority.json");
const NOW: u64 = 1_800_000_000;
const PRIVATE_MARKER: &str = "invented-sample-body-and-secret-marker";

fn fixture() -> (Value, Value) {
    (
        serde_json::from_slice(CORPUS).unwrap(),
        serde_json::from_slice(AUTHORITY).unwrap(),
    )
}

fn fake_digest(number: u32) -> String {
    format!("{number:064x}")
}

fn params<'a>(pin: &'a Digest, target: &'a Digest, purpose: Purpose) -> TrustedInputs<'a> {
    TrustedInputs {
        authority_sha256: pin,
        target_sha256: target,
        purpose,
        now_unix_s: NOW,
    }
}

fn evaluate(corpus: &Value, mut authority: Value, purpose: Purpose) -> Result<(), Rejection> {
    let corpus = serde_json::to_vec(corpus).unwrap();
    authority["corpus_sha256"] = json!(format!("{:x}", Sha256::digest(&corpus)));
    let authority = serde_json::to_vec(&authority).unwrap();
    let target = Digest::try_from(fake_digest(103)).unwrap();
    check(
        &corpus,
        &authority,
        params(&digest(&authority), &target, purpose),
    )
}

#[test]
fn accepts_only_pinned_exact_bytes_and_target() {
    let pin = Digest::try_from(
        "46d355aa33b575f946264ba553888df8a375cde0fef539c8c668b905782c36f4".to_owned(),
    )
    .unwrap();
    let target = Digest::try_from(fake_digest(103)).unwrap();
    for _ in 0..2 {
        assert_eq!(
            check(
                CORPUS,
                AUTHORITY,
                params(&pin, &target, Purpose::SoftwareFixture)
            ),
            Ok(())
        );
    }
    let mut changed_authority = AUTHORITY.to_vec();
    changed_authority.push(b' ');
    assert_eq!(
        check(
            CORPUS,
            &changed_authority,
            params(&pin, &target, Purpose::SoftwareFixture)
        ),
        Err(Rejection::UnboundAuthority)
    );
    let mut changed_corpus = CORPUS.to_vec();
    changed_corpus.push(b' ');
    assert_eq!(
        check(
            &changed_corpus,
            AUTHORITY,
            params(&pin, &target, Purpose::SoftwareFixture)
        ),
        Err(Rejection::UnboundCorpus)
    );
    assert_eq!(
        check(
            CORPUS,
            AUTHORITY,
            params(&pin, &digest(b"other target"), Purpose::SoftwareFixture)
        ),
        Err(Rejection::MissingTrainingCoverage)
    );
}

#[test]
fn rejects_empty_missing_and_mixed_inputs() {
    let (mut corpus, mut authority) = fixture();
    let purpose = Purpose::SoftwareFixture;
    authority["training"]["complete"] = json!(false);
    assert_eq!(
        evaluate(&corpus, authority, purpose),
        Err(Rejection::MissingTrainingCoverage)
    );
    let (_, mut authority) = fixture();
    authority["training"]["rows"] = json!([]);
    assert_eq!(
        evaluate(&corpus, authority, purpose),
        Err(Rejection::MissingTrainingCoverage)
    );
    let (_, mut authority) = fixture();
    authority["admissions"] = json!([]);
    assert_eq!(
        evaluate(&corpus, authority, purpose),
        Err(Rejection::MissingAdmission)
    );
    let (_, authority) = fixture();
    corpus["cases"][0]["cohort"] = json!("consented_real");
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::MixedCohort)
    );
    corpus["cases"] = json!([]);
    assert_eq!(
        evaluate(&corpus, authority, purpose),
        Err(Rejection::InsufficientData)
    );
}

#[test]
fn rejects_lineage_overlap_in_every_exact_domain() {
    let (corpus, authority) = fixture();
    for field in [
        "source_id_sha256",
        "source_artifact_sha256",
        "content_sha256",
        "thread_sha256",
        "family_sha256",
    ] {
        let mut candidate = corpus.clone();
        candidate["cases"][0]["lineage"][field] = authority["training"]["rows"][0][field].clone();
        assert_eq!(
            evaluate(&candidate, authority.clone(), Purpose::SoftwareFixture),
            Err(Rejection::TrainingOverlap),
            "{field}"
        );
    }
    let mut second_row = authority["training"]["rows"][0].clone();
    second_row["content_sha256"] = corpus["cases"][0]["lineage"]["content_sha256"].clone();
    let (_, mut multiple_rows) = fixture();
    multiple_rows["training"]["rows"]
        .as_array_mut()
        .unwrap()
        .push(second_row);
    assert_eq!(
        evaluate(&corpus, multiple_rows, Purpose::SoftwareFixture),
        Err(Rejection::TrainingOverlap)
    );
}

#[test]
fn rejects_near_overlap_at_inclusive_threshold_and_duplicate_corpus_members() {
    let (mut corpus, mut authority) = fixture();
    let benchmark = corpus["cases"][0]["lineage"]["shingle_sha256"].clone();
    let training = &mut authority["training"]["rows"][0]["shingle_sha256"];
    *training = json!(&benchmark.as_array().unwrap()[..3]);
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::SoftwareFixture),
        Ok(())
    );
    authority["training"]["rows"][0]["shingle_sha256"] = json!(&benchmark.as_array().unwrap()[..4]);
    assert_eq!(
        evaluate(&corpus, authority, Purpose::SoftwareFixture),
        Err(Rejection::TrainingOverlap)
    );

    let (_, mut authority) = fixture();
    let mut copy = corpus["cases"][0].clone();
    corpus["cases"].as_array_mut().unwrap().push(copy.clone());
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::SoftwareFixture),
        Err(Rejection::DuplicateCase)
    );
    copy["case_id"] = json!(fake_digest(121));
    corpus["cases"][1] = copy;
    let mut admission = authority["admissions"][0].clone();
    admission["case_id"] = json!(fake_digest(121));
    authority["admissions"]
        .as_array_mut()
        .unwrap()
        .push(admission);
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::SoftwareFixture),
        Err(Rejection::DuplicateContent)
    );
    corpus["cases"][1]["lineage"]["content_sha256"] = json!(fake_digest(122));
    assert_eq!(
        evaluate(&corpus, authority, Purpose::SoftwareFixture),
        Err(Rejection::DuplicateContent)
    );
}

#[test]
fn requires_separate_evaluation_and_redistribution_grants() {
    let (corpus, mut authority) = fixture();
    authority["purpose"] = json!("public_evaluation");
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::SoftwareFixture),
        Err(Rejection::InvalidAdmission)
    );
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::PublicEvaluation),
        Err(Rejection::UnknownRights)
    );
    let fake_grant = json!({"status":"granted", "evidence_sha256":fake_digest(118)});
    authority["admissions"][0]["evaluation"] = fake_grant.clone();
    authority["admissions"][0]["redistribution"]["status"] = json!("denied");
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::PublicEvaluation),
        Err(Rejection::DeniedRights)
    );
    authority["admissions"][0]["redistribution"]["status"] = json!("granted");
    assert_eq!(
        evaluate(&corpus, authority.clone(), Purpose::PublicEvaluation),
        Err(Rejection::UnknownRights)
    );
    authority["admissions"][0]["redistribution"] = fake_grant;
    assert_eq!(
        evaluate(&corpus, authority, Purpose::PublicEvaluation),
        Ok(())
    );
}

#[test]
fn checks_real_shaped_consent_only_with_simulated_authority() {
    let (mut corpus, mut authority) = fixture();
    let purpose = Purpose::PrivateEvaluation;
    corpus["cohort"] = json!("consented_real");
    corpus["cases"][0]["cohort"] = json!("consented_real");
    authority["purpose"] = json!("private_evaluation");
    authority["admissions"][0]["evaluation"] =
        json!({"status":"granted", "evidence_sha256":fake_digest(118)});
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::MissingConsent)
    );
    let valid = json!({
        "purpose":"evaluation",
        "decision":{"status":"granted", "evidence_sha256":fake_digest(119)},
        "issued_at_unix_s":NOW,
        "expires_at_unix_s":NOW + 1
    });
    authority["admissions"][0]["consent"] = valid.clone();
    assert_eq!(evaluate(&corpus, authority.clone(), purpose), Ok(()));
    authority["admissions"][0]["consent"]["decision"]["status"] = json!("denied");
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::DeniedRights)
    );
    authority["admissions"][0]["consent"] = valid.clone();
    authority["admissions"][0]["consent"]["issued_at_unix_s"] = json!(NOW - 1);
    authority["admissions"][0]["consent"]["expires_at_unix_s"] = json!(NOW);
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::ExpiredConsent)
    );
    authority["admissions"][0]["consent"]["issued_at_unix_s"] = json!(NOW + 1);
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::InvalidConsent)
    );
    authority["admissions"][0]["consent"] = valid.clone();
    authority["admissions"][0]["consent"]["expires_at_unix_s"] = json!("2026-99-99");
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::MalformedAuthority)
    );
    authority["admissions"][0]["consent"] = valid;
    authority["purpose"] = json!("public_evaluation");
    assert_eq!(
        evaluate(&corpus, authority, Purpose::PublicEvaluation),
        Err(Rejection::UnavailableCohort)
    );
}

#[test]
fn action_assessment_cannot_treat_a_fallback_as_an_observed_action() {
    let (mut corpus, authority) = fixture();
    let purpose = Purpose::SoftwareFixture;
    corpus["cases"][0]["action_assessed"] = json!(false);
    assert_eq!(
        evaluate(&corpus, authority.clone(), purpose),
        Err(Rejection::MalformedAnnotation)
    );
    corpus["cases"][0]["annotation"]["suggested_action"] = json!("review");
    assert_eq!(evaluate(&corpus, authority.clone(), purpose), Ok(()));
    corpus["cases"][0]["annotation"]["status"] = json!("unknown");
    corpus["cases"][0]["annotation"]["topics"] = json!([]);
    corpus["cases"][0]["annotation"]["priority"] = json!("unknown");
    assert_eq!(evaluate(&corpus, authority.clone(), purpose), Ok(()));
    corpus["cases"][0]["action_assessed"] = json!(true);
    assert_eq!(
        evaluate(&corpus, authority, purpose),
        Err(Rejection::MalformedAnnotation)
    );
}

#[test]
fn rejects_bad_annotations_object_shapes_and_raw_values_without_echo() {
    let (corpus, authority) = fixture();
    let purpose = Purpose::SoftwareFixture;
    let mut invalid = corpus.clone();
    invalid["cases"][0]["annotation"]["topics"] = json!(["work", "work"]);
    assert_eq!(
        evaluate(&invalid, authority.clone(), purpose),
        Err(Rejection::MalformedAnnotation)
    );
    invalid["cases"][0]["annotation"]["topics"] = json!([PRIVATE_MARKER]);
    let reason = evaluate(&invalid, authority.clone(), purpose).unwrap_err();
    assert_eq!(reason.code(), "malformed_corpus");
    assert!(!reason.code().contains(PRIVATE_MARKER));

    let mut invalid = corpus.clone();
    invalid["cases"][0]["body"] = json!(PRIVATE_MARKER);
    assert_eq!(
        evaluate(&invalid, authority.clone(), purpose),
        Err(Rejection::MalformedCorpus)
    );
    let mut invalid = corpus.clone();
    invalid["cases"][0]["annotation"]["security"] = json!(["clear", "flagged", "unknown"]);
    assert_eq!(
        evaluate(&invalid, authority.clone(), purpose),
        Err(Rejection::MalformedCorpus)
    );
    let mut invalid = authority.clone();
    invalid["admissions"][0]["contact"] = json!(PRIVATE_MARKER);
    assert_eq!(
        evaluate(&corpus, invalid, purpose),
        Err(Rejection::MalformedAuthority)
    );

    let encoded = String::from_utf8(CORPUS.to_vec()).unwrap();
    let duplicate = encoded.replace(
        "\"cohort\": \"synthetic\",",
        "\"cohort\": \"synthetic\",\"cohort\": \"synthetic\",",
    );
    let mut invalid_authority = authority;
    invalid_authority["corpus_sha256"] =
        json!(format!("{:x}", Sha256::digest(duplicate.as_bytes())));
    let encoded_authority = serde_json::to_vec(&invalid_authority).unwrap();
    assert_eq!(
        check(
            duplicate.as_bytes(),
            &encoded_authority,
            params(
                &digest(&encoded_authority),
                &Digest::try_from(fake_digest(103)).unwrap(),
                purpose
            )
        ),
        Err(Rejection::MalformedCorpus)
    );
}
