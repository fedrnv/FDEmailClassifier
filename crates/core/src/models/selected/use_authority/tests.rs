use super::*;
use ed25519_dalek::{Signer, SigningKey};
use serde_json::{Value, json};

fn object_bytes(value: &Value) -> Vec<u8> {
    let sorted: BTreeMap<_, _> = value.as_object().unwrap().clone().into_iter().collect();
    serde_json::to_vec(&sorted).unwrap()
}

fn sign(key: &SigningKey, domain: &[u8], bytes: &[u8]) -> [u8; 64] {
    let mut message = domain.to_vec();
    message.extend_from_slice(bytes);
    key.sign(&message).to_bytes()
}

fn grant() -> Value {
    json!({"schema":"fdec-private-use-grant/v1","grant_id":"a".repeat(64),
        "manifest_sha256":"b".repeat(64),"description_sha256":"c".repeat(64),
        "installation_sha256":"d".repeat(64),"purpose":"fdfiles-private-classification/v1",
        "evidence_sha256":"e".repeat(64),"not_before":100,"not_after":200})
}

fn status() -> Value {
    json!({"schema":"fdec-private-use-status/v1","installation_sha256":"d".repeat(64),
        "revision":5,"issued_at":120,"expires_at":180,"revoked_grants":[]})
}

fn context(status_bytes: &[u8]) -> UseContext {
    UseContext {
        manifest_digest: ModelDigest::parse(&"b".repeat(64)).unwrap(),
        description_digest: ModelDigest::parse(&"c".repeat(64)).unwrap(),
        installation_digest: ModelDigest::parse(&"d".repeat(64)).unwrap(),
        status_digest: ModelDigest(Sha256::digest(status_bytes).into()),
        minimum_status_revision: 5,
        now_utc_seconds: 150,
        maximum_status_age_seconds: 60,
        maximum_grant_lifetime_seconds: 100,
    }
}

fn run(
    grant: &Value,
    status: &Value,
    change: impl FnOnce(&mut UseContext),
) -> Result<(), RegistryError> {
    let key = SigningKey::from_bytes(&[7; 32]);
    let grant_bytes = object_bytes(grant);
    let status_bytes = object_bytes(status);
    let mut context = context(&status_bytes);
    change(&mut context);
    verify_private_use(
        &key.verifying_key().to_bytes(),
        &grant_bytes,
        &sign(&key, GRANT_DOMAIN, &grant_bytes),
        &status_bytes,
        &sign(&key, STATUS_DOMAIN, &status_bytes),
        &context,
    )
}

fn decode<const N: usize>(hex: &str) -> [u8; N] {
    assert_eq!(hex.len(), N * 2);
    std::array::from_fn(|i| u8::from_str_radix(&hex[2 * i..2 * i + 2], 16).unwrap())
}

#[test]
fn strict_verifier_accepts_independent_rfc8032_vector() {
    // RFC 8032 section 7.1, test 1: independent empty-message signature.
    let key = VerifyingKey::from_bytes(&decode::<32>(
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    ))
    .unwrap();
    let signature = decode::<64>(concat!(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155",
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    ));
    assert_eq!(verify_signature(&key, b"", b"", &signature), Ok(()));
    assert_eq!(
        verify_signature(&key, b"domain", b"", &signature),
        Err(RegistryError::IntegrityMismatch)
    );
}

#[test]
fn authenticated_current_matching_candidate_passes_without_issuing_admission() {
    assert_eq!(run(&grant(), &status(), |_| {}), Ok(()));
    let mut other_revoked = status();
    other_revoked["revoked_grants"] = json!(["1".repeat(64), "f".repeat(64)]);
    assert_eq!(run(&grant(), &other_revoked, |_| {}), Ok(()));
}

#[test]
fn mismatched_scope_time_revision_and_revocation_fail_closed() {
    for (field, value) in [
        ("purpose", json!("fdfiles-public-release/v1")),
        ("manifest_sha256", json!("0".repeat(64))),
        ("description_sha256", json!("0".repeat(64))),
        ("installation_sha256", json!("0".repeat(64))),
        ("evidence_sha256", json!("not-a-digest")),
        ("not_before", json!(151)),
        ("not_after", json!(150)),
    ] {
        let mut document = grant();
        document[field] = value;
        assert_eq!(
            run(&document, &status(), |_| {}),
            Err(RegistryError::ValidationRejected),
            "{field}"
        );
    }
    for (field, value) in [
        ("installation_sha256", json!("0".repeat(64))),
        ("revision", json!(4)),
        ("issued_at", json!(151)),
        ("expires_at", json!(150)),
        ("revoked_grants", json!(["a".repeat(64)])),
        ("revoked_grants", json!(["f".repeat(64), "1".repeat(64)])),
        ("revoked_grants", json!(["1".repeat(64), "1".repeat(64)])),
    ] {
        let mut document = status();
        document[field] = value;
        assert_eq!(
            run(&grant(), &document, |_| {}),
            Err(RegistryError::ValidationRejected),
            "{field}"
        );
    }
    assert_eq!(
        run(&grant(), &status(), |c| c.minimum_status_revision = 0),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(
        run(&grant(), &status(), |c| c.maximum_status_age_seconds = 59),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(
        run(&grant(), &status(), |c| c.maximum_grant_lifetime_seconds =
            99),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(
        run(&grant(), &status(), |c| c.status_digest =
            ModelDigest::parse(&"0".repeat(64)).unwrap()),
        Err(RegistryError::IntegrityMismatch)
    );
}

#[test]
fn changed_signatures_and_ambiguous_documents_are_rejected() {
    let key = SigningKey::from_bytes(&[7; 32]);
    let grant_bytes = object_bytes(&grant());
    let status_bytes = object_bytes(&status());
    let grant_sig = sign(&key, GRANT_DOMAIN, &grant_bytes);
    let status_sig = sign(&key, STATUS_DOMAIN, &status_bytes);
    let c = context(&status_bytes);
    let mut bad = grant_sig;
    bad[0] ^= 1;
    assert_eq!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            &grant_bytes,
            &bad,
            &status_bytes,
            &status_sig,
            &c
        ),
        Err(RegistryError::IntegrityMismatch)
    );
    let mut bad_status = status_sig;
    bad_status[0] ^= 1;
    assert_eq!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            &grant_bytes,
            &grant_sig,
            &status_bytes,
            &bad_status,
            &c
        ),
        Err(RegistryError::IntegrityMismatch)
    );
    assert_eq!(
        verify_private_use(
            &[0; 32],
            &grant_bytes,
            &grant_sig,
            &status_bytes,
            &status_sig,
            &c
        ),
        Err(RegistryError::ValidationRejected)
    );
    let other = SigningKey::from_bytes(&[8; 32]);
    assert_eq!(
        verify_private_use(
            &other.verifying_key().to_bytes(),
            &grant_bytes,
            &grant_sig,
            &status_bytes,
            &status_sig,
            &c
        ),
        Err(RegistryError::IntegrityMismatch)
    );
    assert_eq!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            &grant_bytes,
            &grant_sig,
            &status_bytes,
            &grant_sig,
            &c
        ),
        Err(RegistryError::IntegrityMismatch)
    );
    let spaced = String::from_utf8(grant_bytes.clone())
        .unwrap()
        .replacen(':', ": ", 1);
    assert_eq!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            spaced.as_bytes(),
            &grant_sig,
            &status_bytes,
            &status_sig,
            &c
        ),
        Err(RegistryError::ValidationRejected)
    );
    let duplicate = String::from_utf8(grant_bytes.clone()).unwrap().replacen(
        '{',
        "{\"schema\":\"fdec-private-use-grant/v1\",",
        1,
    );
    assert_eq!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            duplicate.as_bytes(),
            &grant_sig,
            &status_bytes,
            &status_sig,
            &c
        ),
        Err(RegistryError::ValidationRejected)
    );
    let mut unknown = grant();
    unknown["extra"] = json!(true);
    assert_eq!(
        run(&unknown, &status(), |_| {}),
        Err(RegistryError::ValidationRejected)
    );
    let mut wrong_type = grant();
    wrong_type["not_before"] = json!("100");
    assert_eq!(
        run(&wrong_type, &status(), |_| {}),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(
        canonical::<Grant>(&[], MAX_GRANT_BYTES).err(),
        Some(RegistryError::ValidationRejected)
    );
    assert_eq!(
        canonical::<Grant>(&vec![b' '; MAX_GRANT_BYTES + 1], MAX_GRANT_BYTES).err(),
        Some(RegistryError::ValidationRejected)
    );
    assert_eq!(
        canonical::<Status>(&vec![b' '; MAX_STATUS_BYTES + 1], MAX_STATUS_BYTES).err(),
        Some(RegistryError::ValidationRejected)
    );
    let mut excessive = status();
    excessive["revoked_grants"] = json!(
        (0..=MAX_REVOKED_GRANTS)
            .map(|i| format!("{i:064x}"))
            .collect::<Vec<_>>()
    );
    assert_eq!(
        run(&grant(), &excessive, |_| {}),
        Err(RegistryError::ValidationRejected)
    );
}

#[test]
fn time_boundaries_are_inclusive_at_start_and_exclusive_at_expiry() {
    let mut grant = grant();
    let mut status = status();
    grant["not_before"] = json!(150);
    status["issued_at"] = json!(150);
    assert_eq!(run(&grant, &status, |_| {}), Ok(()));
    grant["not_after"] = json!(150);
    assert_eq!(
        run(&grant, &status, |_| {}),
        Err(RegistryError::ValidationRejected)
    );
    grant["not_after"] = json!(200);
    status["expires_at"] = json!(150);
    assert_eq!(
        run(&grant, &status, |_| {}),
        Err(RegistryError::ValidationRejected)
    );
}

#[test]
fn language_grant_is_versioned_exact_bounded_and_signed() {
    let key = SigningKey::from_bytes(&[7; 32]);
    let status_bytes = object_bytes(&status());
    let status_signature = sign(&key, STATUS_DOMAIN, &status_bytes);
    let context = context(&status_bytes);
    let check = |document: &Value, language: &str, domain: &[u8]| {
        let bytes = object_bytes(document);
        verify_private_use_inner(
            &key.verifying_key().to_bytes(),
            &bytes,
            &sign(&key, domain, &bytes),
            &status_bytes,
            &status_signature,
            &context,
            Some(language),
        )
    };
    let mut v2 = grant();
    v2["schema"] = json!("fdec-private-use-grant/v2");
    v2["languages"] = json!(["de", "de-DE", "und"]);
    assert_eq!(check(&v2, "de-DE", LANGUAGE_GRANT_DOMAIN), Ok(()));
    for language in ["DE", "de-de", "en", "", "*", "de--DE"] {
        assert!(
            check(&v2, language, LANGUAGE_GRANT_DOMAIN).is_err(),
            "{language}"
        );
    }
    for languages in [
        json!([]),
        json!(["und", "de"]),
        json!(["de", "de"]),
        json!(["*"]),
        json!(["-de"]),
        json!(["de-"]),
        json!(["de--DE"]),
        json!(["x".repeat(65)]),
        json!(
            (0..=MAX_LANGUAGES)
                .map(|i| format!("a{i:02}"))
                .collect::<Vec<_>>()
        ),
    ] {
        let mut bad = v2.clone();
        bad["languages"] = languages;
        assert!(check(&bad, "de", LANGUAGE_GRANT_DOMAIN).is_err());
    }
    let mut no_languages = v2.clone();
    no_languages.as_object_mut().unwrap().remove("languages");
    assert!(check(&no_languages, "de", LANGUAGE_GRANT_DOMAIN).is_err());
    assert!(check(&grant(), "de", GRANT_DOMAIN).is_err());
    assert!(check(&v2, "de", GRANT_DOMAIN).is_err());
    let mut wrong_schema = v2.clone();
    wrong_schema["schema"] = json!("fdec-private-use-grant/v1");
    assert!(check(&wrong_schema, "de", LANGUAGE_GRANT_DOMAIN).is_err());

    let bytes = object_bytes(&v2);
    let signature = sign(&key, LANGUAGE_GRANT_DOMAIN, &bytes);
    for ambiguous in [
        String::from_utf8(bytes.clone())
            .unwrap()
            .replacen('{', "{\"languages\":[\"de\"],", 1),
        String::from_utf8(bytes.clone())
            .unwrap()
            .replacen(':', ": ", 1),
    ] {
        let ambiguous = ambiguous.as_bytes();
        assert_eq!(
            verify_private_use_inner(
                &key.verifying_key().to_bytes(),
                ambiguous,
                &sign(&key, LANGUAGE_GRANT_DOMAIN, ambiguous),
                &status_bytes,
                &status_signature,
                &context,
                Some("de"),
            ),
            Err(RegistryError::ValidationRejected)
        );
    }
    assert!(
        verify_private_use(
            &key.verifying_key().to_bytes(),
            &bytes,
            &signature,
            &status_bytes,
            &status_signature,
            &context,
        )
        .is_err()
    );
    let mut changed = v2.clone();
    changed["languages"] = json!(["en"]);
    assert_eq!(
        verify_private_use_inner(
            &key.verifying_key().to_bytes(),
            &object_bytes(&changed),
            &signature,
            &status_bytes,
            &status_signature,
            &context,
            Some("en"),
        ),
        Err(RegistryError::IntegrityMismatch)
    );
}
