use super::*;
use crate::models::selected::use_authority::UseContext;
use ed25519_dalek::{Signer, SigningKey};
use serde_json::{Value, json};
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

const MODEL: &[u8] = b"GGUF synthetic payload";
const INSTALLATION: &str = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";
const GRANT_ID: &str = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";

fn digest(bytes: &[u8]) -> ModelDigest {
    ModelDigest(Sha256::digest(bytes).into())
}

fn sign(key: &SigningKey, domain: &[u8], document: &[u8]) -> [u8; 64] {
    let mut message = domain.to_vec();
    message.extend_from_slice(document);
    key.sign(&message).to_bytes()
}

struct Fixture {
    directory: PathBuf,
    model_path: PathBuf,
    prompt_path: PathBuf,
    prompt_bytes: Vec<u8>,
    manifest: Value,
    grant: Value,
    status: Value,
}

impl Fixture {
    fn new() -> Self {
        static SEQUENCE: AtomicU64 = AtomicU64::new(0);
        let directory = std::env::temp_dir().join(format!(
            "fdec-topics-{}-{}",
            std::process::id(),
            SEQUENCE.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&directory).unwrap();
        let prompt = json!({
            "schema": "fdec-mlx-classifier-inference/v1",
            "training_prompt_sha256": "a".repeat(64),
            "system": "Classify the synthetic message.",
            "message_encoding": "system-then-user-canonical-subject-body-json/v1",
            "chat_template_options": {
                "tokenize": true, "return_dict": false,
                "add_generation_prompt": true, "enable_thinking": false
            },
            "model_id": "Qwen/Qwen3-0.6B",
            "model_revision": "c1899de289a04d12100db370d81485cdf75e47ca",
            "max_prompt_tokens": 2048,
            "max_new_tokens": 512,
            "decoding": "greedy-stop-strict-classification-json/v1"
        });
        let canonical = digest(&serde_json::to_vec(&prompt).unwrap());
        let prompt_bytes = serde_json::to_vec_pretty(&prompt).unwrap();
        let prompt_size = prompt_bytes.len();
        let model_hash = digest(MODEL).to_hex();
        let prompt_hash = digest(&prompt_bytes).to_hex();
        let model_path = directory.join(format!("{model_hash}.gguf"));
        let prompt_path = directory.join(format!("{prompt_hash}.json"));
        fs::write(&model_path, MODEL).unwrap();
        fs::write(&prompt_path, &prompt_bytes).unwrap();
        Self {
            directory,
            model_path,
            prompt_path,
            prompt_bytes,
            manifest: json!({
                "schema": SCHEMA, "provider": PROVIDER, "language": "en",
                "model": {"path": MODEL_PATH, "sha256": model_hash, "size": MODEL.len()},
                "evaluated_prompt": {
                    "path": PROMPT_PATH, "sha256": prompt_hash, "size": prompt_size
                },
                "prompt_canonical_sha256": canonical.to_hex()
            }),
            grant: json!({
                "schema": "fdec-private-use-grant/v2",
                "purpose": "fdfiles-private-topic-classification/v1",
                "grant_id": GRANT_ID, "evidence_sha256": "e".repeat(64),
                "installation_sha256": INSTALLATION, "languages": ["en"],
                "not_before": 100, "not_after": 200
            }),
            status: json!({
                "schema": "fdec-private-use-status/v1",
                "installation_sha256": INSTALLATION, "revision": 5,
                "issued_at": 120, "expires_at": 180, "revoked_grants": []
            }),
        }
    }

    fn registry(&self) -> SelectedRegistry {
        let max_file = self.prompt_bytes.len();
        SelectedRegistry::with_budget(&self.directory, max_file, max_file + MODEL.len()).unwrap()
    }

    fn signed(&self) -> Documents {
        let key = SigningKey::from_bytes(&[7; 32]);
        let manifest = serde_json::to_vec(&self.manifest).unwrap();
        let manifest_digest = digest(&manifest);
        let description_digest =
            ModelDigest::parse(self.manifest["prompt_canonical_sha256"].as_str().unwrap()).unwrap();
        let mut grant = self.grant.clone();
        grant["manifest_sha256"] = json!(manifest_digest.to_hex());
        grant["description_sha256"] = json!(description_digest.to_hex());
        let grant = serde_json::to_vec(&grant).unwrap();
        let status = serde_json::to_vec(&self.status).unwrap();
        Documents {
            public_key: key.verifying_key().to_bytes(),
            manifest,
            grant_signature: sign(&key, b"fdec-private-use-grant/v2\0", &grant),
            status_signature: sign(&key, b"fdec-private-use-status/v1\0", &status),
            context: UseContext {
                manifest_digest,
                description_digest,
                installation_digest: ModelDigest::parse(INSTALLATION).unwrap(),
                status_digest: digest(&status),
                minimum_status_revision: 5,
                now_utc_seconds: 150,
                maximum_status_age_seconds: 60,
                maximum_grant_lifetime_seconds: 100,
            },
            grant,
            status,
        }
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        for path in [
            &self.model_path,
            &self.prompt_path,
            &self.directory.join("fixture-target"),
        ] {
            let _ = fs::remove_file(path);
        }
        let _ = fs::remove_dir(&self.directory);
    }
}

struct Documents {
    public_key: [u8; 32],
    manifest: Vec<u8>,
    grant: Vec<u8>,
    grant_signature: [u8; 64],
    status: Vec<u8>,
    status_signature: [u8; 64],
    context: UseContext,
}

impl Documents {
    fn inputs(&self) -> SignedUseInputs<'_> {
        SignedUseInputs {
            issuer_public_key: &self.public_key,
            context: &self.context,
            grant_bytes: &self.grant,
            grant_signature: &self.grant_signature,
            status_bytes: &self.status,
            status_signature: &self.status_signature,
        }
    }

    fn prepare(
        &self,
        registry: &SelectedRegistry,
    ) -> Result<PreliminaryTopicsCandidate, RegistryError> {
        PreliminaryTopicsCandidate::prepare(registry, &self.manifest, &self.inputs())
    }
}

#[test]
fn two_payloads_prepare_within_caps_and_remain_immutable() {
    let fixture = Fixture::new();
    let registry = fixture.registry();
    let signed = fixture.signed();
    assert_eq!(fs::read_dir(&fixture.directory).unwrap().count(), 2);
    let candidate = signed.prepare(&registry).unwrap();
    assert_eq!(candidate.provider(), PROVIDER);
    assert_eq!(candidate.language(), "en");
    assert!(candidate.manifest_digest() == signed.context.manifest_digest);
    assert!(candidate.prompt_canonical_digest() == signed.context.description_digest);
    assert!(candidate.prompt().digest() != candidate.prompt_canonical_digest());
    assert_eq!(candidate.model().bytes(), MODEL);
    assert_eq!(candidate.prompt().bytes(), fixture.prompt_bytes);
    assert_eq!(candidate.recheck(&signed.inputs()), Ok(()));
    let used = registry.budget_status().unwrap();
    assert_eq!(used.used_bytes, used.limit_bytes);
    assert!(matches!(
        signed.prepare(&registry),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(registry.view().unwrap().revision(), 0);

    fs::remove_file(&fixture.model_path).unwrap();
    fs::write(&fixture.prompt_path, b"replaced").unwrap();
    assert_eq!(candidate.model().bytes(), MODEL);
    assert_eq!(candidate.prompt().bytes(), fixture.prompt_bytes);
    assert_eq!(candidate.recheck(&signed.inputs()), Ok(()));
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn rejects_unknown_roles_changed_language_and_invalid_role_paths() {
    for (field, value) in [
        ("base_encoder", json!("extra")),
        ("provider", json!("1234_step960")),
        ("language", json!("fr")),
        ("prompt_canonical_sha256", json!("f".repeat(64))),
    ] {
        let mut fixture = Fixture::new();
        fixture.manifest[field] = value;
        let registry = fixture.registry();
        assert!(
            matches!(
                fixture.signed().prepare(&registry),
                Err(RegistryError::ValidationRejected)
            ),
            "{field}"
        );
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
    for path in [
        "../target",
        "/runtime-contract.json",
        "other\\target",
        MODEL_PATH,
    ] {
        let mut fixture = Fixture::new();
        fixture.manifest["evaluated_prompt"]["path"] = json!(path);
        assert!(matches!(
            fixture.signed().prepare(&fixture.registry()),
            Err(RegistryError::ValidationRejected)
        ));
    }
}

#[test]
fn rejects_altered_missing_or_wrong_size_payloads_without_leaks() {
    let mut fixture = Fixture::new();
    let registry = fixture.registry();
    let signed = fixture.signed();
    let mut tampered_manifest = signed.manifest.clone();
    tampered_manifest.push(b' ');
    assert!(matches!(
        PreliminaryTopicsCandidate::prepare(&registry, &tampered_manifest, &signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));

    let mut tampered = fixture.prompt_bytes.clone();
    tampered[0] = b'[';
    fs::write(&fixture.prompt_path, tampered).unwrap();
    assert!(matches!(
        signed.prepare(&registry),
        Err(RegistryError::IntegrityMismatch)
    ));
    fs::write(&fixture.prompt_path, &fixture.prompt_bytes).unwrap();
    fs::write(&fixture.model_path, vec![b'x'; MODEL.len()]).unwrap();
    assert!(matches!(
        signed.prepare(&registry),
        Err(RegistryError::IntegrityMismatch)
    ));
    fs::write(&fixture.model_path, MODEL).unwrap();
    fixture.manifest["model"]["size"] = json!(MODEL.len() + 1);
    assert!(matches!(
        fixture.signed().prepare(&registry),
        Err(RegistryError::ValidationRejected)
    ));
    fs::remove_file(&fixture.model_path).unwrap();
    assert!(matches!(
        signed.prepare(&registry),
        Err(RegistryError::Unavailable)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);
}

#[test]
fn grants_are_role_scoped_and_current_on_preparation_and_recheck() {
    let mut fixture = Fixture::new();
    let registry = fixture.registry();
    let signed = fixture.signed();
    let candidate = signed.prepare(&registry).unwrap();
    assert_eq!(
        signed.inputs().verify_language("en"),
        Err(RegistryError::ValidationRejected)
    );

    fixture.grant["purpose"] = json!("fdfiles-private-classification/v1");
    let wrong_role = fixture.signed();
    assert_eq!(wrong_role.inputs().verify_language("en"), Ok(()));
    assert!(matches!(
        wrong_role.prepare(&registry),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(
        candidate.recheck(&wrong_role.inputs()),
        Err(RegistryError::ValidationRejected)
    );

    fixture.grant["purpose"] = json!("fdfiles-private-topic-classification/v1");
    let mut wrong_installation = fixture.signed();
    wrong_installation.context.installation_digest = digest(b"other installation");
    assert!(wrong_installation.prepare(&registry).is_err());
    fixture.status["revision"] = json!(4);
    let rolled_back = fixture.signed();
    assert!(matches!(
        rolled_back.prepare(&registry),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(
        candidate.recheck(&rolled_back.inputs()),
        Err(RegistryError::ValidationRejected)
    );

    fixture.status["revision"] = json!(6);
    let mut expired = fixture.signed();
    expired.context.now_utc_seconds = 180;
    assert!(matches!(
        expired.prepare(&registry),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(
        candidate.recheck(&expired.inputs()),
        Err(RegistryError::ValidationRejected)
    );

    let renewed = fixture.signed();
    assert_eq!(candidate.recheck(&renewed.inputs()), Ok(()));
    fixture.status["revoked_grants"] = json!([GRANT_ID]);
    let revoked = fixture.signed();
    assert!(matches!(
        revoked.prepare(&registry),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(
        candidate.recheck(&revoked.inputs()),
        Err(RegistryError::ValidationRejected)
    );
}

#[test]
fn rejects_symlink_at_either_cache_entry() {
    #[cfg(target_os = "linux")]
    use std::os::unix::fs::symlink;
    #[cfg(windows)]
    use std::os::windows::fs::symlink_file as symlink;
    for model_entry in [true, false] {
        let fixture = Fixture::new();
        let path = if model_entry {
            &fixture.model_path
        } else {
            &fixture.prompt_path
        };
        let target = fixture.directory.join("fixture-target");
        fs::rename(path, &target).unwrap();
        symlink(&target, path).unwrap();
        let registry = fixture.registry();
        assert!(matches!(
            fixture.signed().prepare(&registry),
            Err(RegistryError::Unavailable | RegistryError::InvalidFile)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}
