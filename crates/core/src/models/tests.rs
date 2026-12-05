use super::*;
use std::fs;
use std::sync::atomic::{AtomicU64, Ordering};
#[cfg(any(target_os = "linux", windows))]
use std::sync::{Arc, Barrier};
#[cfg(any(target_os = "linux", windows))]
use std::thread;

const ABC: &str = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
static CACHE_SEQUENCE: AtomicU64 = AtomicU64::new(0);

#[test]
fn stream_verification_rejects_bad_length_digest_and_io_without_retaining_bytes() {
    use std::io::{Cursor, Error, ErrorKind, Read};
    let expected = ModelDigest::parse(ABC).unwrap();
    assert!(verify_stream(Cursor::new(b"abc"), 3, expected).is_ok());
    assert!(matches!(
        verify_stream(Cursor::new(b"ab"), 3, expected),
        Err(RegistryError::InvalidFile)
    ));
    assert!(matches!(
        verify_stream(Cursor::new(b"abcd"), 3, expected),
        Err(RegistryError::InvalidFile)
    ));
    assert!(matches!(
        verify_stream(Cursor::new(b"xyz"), 3, expected),
        Err(RegistryError::IntegrityMismatch)
    ));
    struct Fault;
    impl Read for Fault {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            Err(Error::other("synthetic read failure"))
        }
    }
    assert!(matches!(
        verify_stream(Fault, 3, expected),
        Err(RegistryError::Unavailable)
    ));
    struct InterruptOnce {
        inner: Cursor<&'static [u8]>,
        interrupted: bool,
    }
    impl Read for InterruptOnce {
        fn read(&mut self, buffer: &mut [u8]) -> io::Result<usize> {
            if !self.interrupted {
                self.interrupted = true;
                return Err(Error::from(ErrorKind::Interrupted));
            }
            self.inner.read(buffer)
        }
    }
    assert!(
        verify_stream(
            InterruptOnce {
                inner: Cursor::new(b"abc"),
                interrupted: false
            },
            3,
            expected
        )
        .is_ok()
    );
}

struct Cache {
    root: PathBuf,
    files: Vec<PathBuf>,
}

impl Cache {
    fn new() -> Self {
        let root = std::env::temp_dir().join(format!(
            "fdec-025-{}-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos(),
            CACHE_SEQUENCE.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&root).unwrap();
        Self {
            root,
            files: Vec::new(),
        }
    }

    #[cfg(any(target_os = "linux", windows))]
    fn put_as(&mut self, digest: ModelDigest, bytes: &[u8]) -> PathBuf {
        let file = self.root.join(format!("{}.gguf", digest.to_hex()));
        assert_eq!(file.parent(), Some(self.root.as_path()));
        fs::write(&file, bytes).unwrap();
        self.files.push(file.clone());
        file
    }
}

impl Drop for Cache {
    fn drop(&mut self) {
        for file in &self.files {
            if file.parent() == Some(self.root.as_path()) {
                let _ = fs::remove_file(file);
            }
        }
        let _ = fs::remove_dir(&self.root);
    }
}

fn digest(bytes: &[u8]) -> ModelDigest {
    ModelDigest(Sha256::digest(bytes).into())
}

#[cfg(all(target_os = "linux", target_pointer_width = "64"))]
#[test]
fn shared_linux_snapshot_seals_identity_and_retains_one_reservation() {
    use std::io::Write;
    let mut cache = Cache::new();
    let id = digest(b"original");
    let path = cache.put_as(id, b"original");
    let registry = Registry::with_budget(&cache.root, 8, 8).unwrap();
    let candidate = registry.prepare_with_storage(id, "gguf", true).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, 8);
    assert_eq!(candidate.snapshot.bytes(), b"original");
    fs::write(&path, b"modified").unwrap();
    assert_eq!(candidate.snapshot.bytes(), b"original");
    let sealed = candidate.snapshot.seal_for_native().unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, 8);
    assert_eq!(fs::read(sealed.path()).unwrap(), b"original");
    let mut writer = OpenOptions::new().write(true).open(sealed.path()).unwrap();
    assert!(writer.write_all(b"X").is_err());
    assert!(writer.set_len(1).is_err());
    drop(writer);
    let fd_path = sealed.path().to_owned();
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 8);
    assert_eq!(fs::read(&fd_path).unwrap(), b"original");
    drop(sealed);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(!fd_path.exists());
}

#[cfg(all(target_os = "linux", target_pointer_width = "64"))]
#[test]
fn shared_linux_snapshot_rejects_bad_inputs_and_rolls_back() {
    use std::io::{self, Cursor};
    let mut cache = Cache::new();
    let id = digest(b"abc");
    cache.put_as(id, b"bad");
    let registry = Registry::with_budget(&cache.root, 8, 8).unwrap();
    assert!(matches!(
        registry.prepare_with_storage(id, "gguf", true),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert!(matches!(
        registry.prepare_with_storage(id, "json", true),
        Err(RegistryError::InvalidConfiguration)
    ));
    let budget = &registry.budget;
    for (bytes, length) in [(&b""[..], 0), (&b"ab"[..], 3), (&b"abcd"[..], 3)] {
        assert!(matches!(
            sealed::read_shared(Cursor::new(bytes), length, id, budget),
            Err(RegistryError::InvalidFile)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
    struct Broken;
    impl Read for Broken {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            Err(io::Error::other("synthetic"))
        }
    }
    assert!(matches!(
        sealed::read_shared(Broken, 3, id, budget),
        Err(RegistryError::Unavailable)
    ));
    assert!(matches!(
        sealed::read_shared(Cursor::new(b"abc"), 9, id, budget),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(not(all(target_os = "linux", target_pointer_width = "64")))]
#[test]
fn shared_linux_snapshot_mode_fails_closed_on_unsupported_platform() {
    let cache = Cache::new();
    assert!(matches!(
        selected::SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8, 8),
        Err(RegistryError::UnsupportedPlatform)
    ));
}

#[cfg(all(windows, feature = "llama-cpp"))]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn windows_exclusive_snapshot_loads_native_and_retains_budget() {
    use crate::inference::{self, AdmittedModel, Configuration, Control, InferenceError};
    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture");
    let bytes = fs::read(path).unwrap();
    let fixture_digest = digest(&bytes);
    assert_eq!(
        fixture_digest.to_hex(),
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    );
    let mut cache = Cache::new();
    cache.put_as(fixture_digest, &bytes);
    let registry = Registry::with_budget(&cache.root, bytes.len() + 1024, bytes.len() * 3).unwrap();
    let candidate = registry.prepare(fixture_digest).unwrap();
    let protected = Arc::new(candidate.snapshot.windows_for_native(&cache.root).unwrap());
    let staged_path = protected.path.clone();
    let weak = Arc::downgrade(&protected);
    let admitted = AdmittedModel {
        path: PathBuf::new(),
        lease: Arc::new(protected._lease._file.try_clone().unwrap()),
        windows_snapshot: Some(Arc::clone(&protected)),
        evaluated_prompt: None,
    };
    let mut model =
        inference::load(&admitted, Configuration::default()).expect("technical handle load");
    assert!(matches!(
        inference::load(&admitted, Configuration::default()),
        Err(InferenceError::ModelUnavailable)
    ));
    drop(admitted);
    drop(protected);
    assert!(weak.upgrade().is_some());
    assert!(std::fs::File::open(&staged_path).is_err());
    assert!(!model.tokenize("1").unwrap().is_empty());
    let cancelled = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(30));
    cancelled.cancel();
    assert!(matches!(
        model.generate_controlled("1", 4, &cancelled),
        Err(InferenceError::Cancelled)
    ));
    assert!(matches!(
        model.security_features("synthetic", &cancelled),
        Err(InferenceError::Cancelled)
    ));
    let control = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(30));
    let features = model.security_features("synthetic", &control).unwrap();
    assert_eq!(features.len(), 32);
    assert!(features.iter().all(|value| value.is_finite()));
    let first = model.generate("1", 4).unwrap();
    assert!(!first.is_empty());
    assert_eq!(first, model.generate("1", 4).unwrap());
    drop(model);
    assert!(weak.upgrade().is_none());
    assert!(!staged_path.exists());
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        candidate.snapshot.bytes.capacity()
    );

    let invalid_bytes = b"not a GGUF model";
    let invalid_digest = digest(invalid_bytes);
    cache.put_as(invalid_digest, invalid_bytes);
    let invalid = registry.prepare(invalid_digest).unwrap();
    let invalid_protected = Arc::new(invalid.snapshot.windows_for_native(&cache.root).unwrap());
    let invalid_path = invalid_protected.path.clone();
    let invalid_admitted = AdmittedModel {
        path: PathBuf::new(),
        lease: Arc::new(invalid_protected._lease._file.try_clone().unwrap()),
        windows_snapshot: Some(Arc::clone(&invalid_protected)),
        evaluated_prompt: None,
    };
    assert!(matches!(
        inference::load(&invalid_admitted, Configuration::default()),
        Err(InferenceError::InvalidModel)
    ));
    assert!(
        !invalid_protected
            ._lease
            .in_use
            .load(std::sync::atomic::Ordering::Acquire)
    );
    drop(invalid_admitted);
    drop(invalid_protected);
    assert!(!invalid_path.exists());
    let cache_path = cache.root.clone();
    drop(cache);
    assert!(!cache_path.exists());
}

#[test]
fn digest_parser_rejects_bad_names_and_accepts_known_sha256() {
    let value = ModelDigest::parse(ABC).unwrap();
    assert_eq!(value.to_hex(), ABC);
    assert!(matches!(
        ModelDigest::parse("../other"),
        Err(RegistryError::InvalidDigest)
    ));
    assert!(matches!(
        ModelDigest::parse(&ABC.to_uppercase()),
        Err(RegistryError::InvalidDigest)
    ));
    assert!(matches!(
        ModelDigest::parse(&"g".repeat(64)),
        Err(RegistryError::InvalidDigest)
    ));
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn retained_views_count_until_last_owner_drops_and_rollback_remains_available() {
    let mut cache = Cache::new();
    let a = digest(b"one");
    let b = digest(b"two");
    let c = digest(b"six");
    for (id, value) in [(a, &b"one"[..]), (b, &b"two"[..]), (c, &b"six"[..])] {
        cache.put_as(id, value);
    }
    let registry = Registry::with_budget(&cache.root, 3, 9).unwrap();
    assert_eq!(
        registry.activate(registry.prepare(a).unwrap(), 0, |_| true),
        Ok(1)
    );
    let original = registry.view().unwrap();
    assert_eq!(
        registry.activate(registry.prepare(b).unwrap(), 1, |_| true),
        Ok(2)
    );
    assert_eq!(
        registry.activate(registry.prepare(c).unwrap(), 2, |_| true),
        Ok(3)
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 9);
    assert!(matches!(
        registry.prepare(a),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(registry.view().unwrap().revision(), 3);
    assert_eq!(original.snapshot().unwrap().bytes(), b"one");
    assert_eq!(registry.rollback(3), Ok(4));
    assert_eq!(registry.view().unwrap().snapshot().unwrap().bytes(), b"two");
    drop(original);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 6);
    let candidate = registry.prepare(a).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, 9);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 6);
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn concurrent_preparations_share_one_bounded_budget() {
    let mut cache = Cache::new();
    let model = digest(b"one");
    cache.put_as(model, b"one");
    let registry = Arc::new(Registry::with_budget(&cache.root, 3, 12).unwrap());
    let barrier = Arc::new(Barrier::new(17));
    let workers: Vec<_> = (0..16)
        .map(|_| {
            let registry = Arc::clone(&registry);
            let barrier = Arc::clone(&barrier);
            thread::spawn(move || {
                barrier.wait();
                registry.prepare(model)
            })
        })
        .collect();
    barrier.wait();
    let mut held = Vec::new();
    let mut rejected = 0;
    for worker in workers {
        match worker.join().unwrap() {
            Ok(candidate) => held.push(candidate),
            Err(RegistryError::BudgetExceeded) => rejected += 1,
            Err(_) => panic!("unexpected preparation error"),
        }
    }
    assert_eq!(held.len(), 4);
    assert_eq!(rejected, 12);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 12);
    drop(held);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(registry.prepare(model).is_ok());
}

#[test]
fn read_failures_and_changed_length_release_reservation() {
    let budget = Arc::new(Budget {
        limit: 6,
        used: Mutex::new(0),
    });
    for (input, length, expected_error) in [
        (&b"one!"[..], 3, RegistryError::InvalidFile),
        (&b"on"[..], 3, RegistryError::InvalidFile),
        (&b"two"[..], 3, RegistryError::IntegrityMismatch),
    ] {
        assert!(
            matches!(read_snapshot(std::io::Cursor::new(input), length, digest(b"one"), &budget), Err(error) if error == expected_error)
        );
        assert_eq!(*budget.used.lock().unwrap(), 0);
    }
    struct Fails;
    impl Read for Fails {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            Err(io::Error::other("synthetic"))
        }
    }
    assert!(matches!(
        read_snapshot(Fails, 3, digest(b"one"), &budget),
        Err(RegistryError::Unavailable)
    ));
    assert_eq!(*budget.used.lock().unwrap(), 0);
}

#[test]
fn budget_configuration_is_explicit_and_default_is_bounded() {
    let cache = Cache::new();
    assert!(matches!(
        Registry::with_budget(&cache.root, 4, 3),
        Err(RegistryError::InvalidConfiguration)
    ));
    assert!(matches!(
        Registry::with_budget(&cache.root, 0, 0),
        Err(RegistryError::InvalidConfiguration)
    ));
    let registry = Registry::new(&cache.root, 4).unwrap();
    assert_eq!(
        registry.budget_status().unwrap(),
        BudgetStatus {
            used_bytes: 0,
            limit_bytes: 12
        }
    );
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn rejected_activation_releases_candidate_without_changing_active_snapshot() {
    let mut cache = Cache::new();
    let a = digest(b"one");
    let b = digest(b"two");
    cache.put_as(a, b"one");
    cache.put_as(b, b"two");
    let registry = Registry::with_budget(&cache.root, 3, 6).unwrap();
    assert_eq!(
        registry.activate(registry.prepare(a).unwrap(), 0, |_| true),
        Ok(1)
    );
    let candidate = registry.prepare(b).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, 6);
    assert_eq!(
        registry.activate(candidate, 1, |_| false),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 3);
    let view = registry.view().unwrap();
    assert_eq!(view.revision(), 1);
    assert_eq!(view.snapshot().unwrap().bytes(), b"one");
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn verification_switch_rollback_and_old_views_are_atomic() {
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    let xyz = digest(b"xyz");
    cache.put_as(abc, b"abc");
    let xyz_path = cache.put_as(xyz, b"xyz");
    let registry = Registry::new(&cache.root, 32).unwrap();

    let rejected = registry.prepare(abc).unwrap();
    assert_eq!(
        registry.activate(rejected, 0, |_| false),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(registry.view().unwrap().revision(), 0);
    assert_eq!(
        registry.activate(registry.prepare(abc).unwrap(), 0, |_| true),
        Ok(1)
    );
    let original = registry.view().unwrap();
    assert_eq!(original.snapshot().unwrap().bytes(), b"abc");
    let rejected_reload = registry.prepare(xyz).unwrap();
    assert_eq!(
        registry.activate(rejected_reload, 1, |_| false),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(registry.view().unwrap().snapshot().unwrap().bytes(), b"abc");

    let prepared = registry.prepare(xyz).unwrap();
    fs::write(&xyz_path, b"changed").unwrap();
    assert_eq!(
        registry.activate(prepared, 1, |candidate| candidate.bytes() == b"xyz"),
        Ok(2)
    );
    let second = registry.view().unwrap();
    assert_eq!(second.snapshot().unwrap().bytes(), b"xyz");
    assert_eq!(original.snapshot().unwrap().bytes(), b"abc");
    assert!(matches!(
        registry.prepare(xyz),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert_eq!(registry.rollback(1), Err(RegistryError::Conflict));
    assert_eq!(registry.rollback(2), Ok(3));
    assert_eq!(registry.view().unwrap().snapshot().unwrap().bytes(), b"abc");
    assert_eq!(second.snapshot().unwrap().bytes(), b"xyz");
    assert_eq!(registry.rollback(3), Ok(4));
    assert_eq!(registry.view().unwrap().snapshot().unwrap().bytes(), b"xyz");
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn validator_can_reconfigure_without_deadlock_and_outer_swap_detects_conflict() {
    let mut cache = Cache::new();
    let a = digest(b"one");
    let b = digest(b"two");
    cache.put_as(a, b"one");
    cache.put_as(b, b"two");
    let registry = Registry::new(&cache.root, 16).unwrap();
    let outer = registry.prepare(a).unwrap();
    let inner = registry.prepare(b).unwrap();
    let result = registry.activate(outer, 0, |_| {
        assert_eq!(registry.activate(inner, 0, |_| true), Ok(1));
        true
    });
    assert_eq!(result, Err(RegistryError::Conflict));
    assert_eq!(registry.view().unwrap().snapshot().unwrap().bytes(), b"two");
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn invalid_files_and_cross_registry_candidates_leave_state_unchanged() {
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    let missing = digest(b"missing");
    cache.put_as(abc, b"abcd");
    let small = Registry::new(&cache.root, 3).unwrap();
    assert!(matches!(small.prepare(abc), Err(RegistryError::TooLarge)));
    assert!(matches!(
        small.prepare(missing),
        Err(RegistryError::Unavailable)
    ));
    assert_eq!(small.rollback(0), Err(RegistryError::NoPrevious));
    let larger = Registry::new(&cache.root, 10).unwrap();
    assert!(matches!(
        larger.prepare(abc),
        Err(RegistryError::IntegrityMismatch)
    ));
    cache.put_as(abc, b"abc");
    let candidate = larger.prepare(abc).unwrap();
    assert_eq!(
        small.activate(candidate, 0, |_| true),
        Err(RegistryError::WrongRegistry)
    );
    assert_eq!(small.view().unwrap().revision(), 0);
    assert!(small.view().unwrap().snapshot().is_none());
    assert!(matches!(
        Registry::new(&cache.root, 0),
        Err(RegistryError::InvalidConfiguration)
    ));
    let empty = digest(b"");
    cache.put_as(empty, b"");
    assert!(matches!(
        larger.prepare(empty),
        Err(RegistryError::InvalidFile)
    ));
    assert!(
        !RegistryError::Unavailable
            .to_string()
            .contains(&cache.root.to_string_lossy().to_string())
    );
}

#[test]
#[cfg(any(target_os = "linux", windows))]
fn concurrent_reconfigurations_do_not_lose_an_update() {
    let mut cache = Cache::new();
    let a = digest(b"one");
    let b = digest(b"two");
    cache.put_as(a, b"one");
    cache.put_as(b, b"two");
    let registry = Arc::new(Registry::new(&cache.root, 16).unwrap());
    let first = registry.prepare(a).unwrap();
    let second = registry.prepare(b).unwrap();
    let barrier = Arc::new(Barrier::new(2));
    let handles: Vec<_> = [first, second]
        .into_iter()
        .map(|candidate| {
            let registry = Arc::clone(&registry);
            let barrier = Arc::clone(&barrier);
            thread::spawn(move || {
                registry.activate(candidate, 0, |_| {
                    barrier.wait();
                    true
                })
            })
        })
        .collect();
    let results: Vec<_> = handles
        .into_iter()
        .map(|handle| handle.join().unwrap())
        .collect();
    assert_eq!(results.iter().filter(|result| **result == Ok(1)).count(), 1);
    assert_eq!(
        results
            .iter()
            .filter(|result| **result == Err(RegistryError::Conflict))
            .count(),
        1
    );
    let view = registry.view().unwrap();
    assert_eq!(view.revision(), 1);
    assert!(matches!(view.snapshot().unwrap().bytes(), b"one" | b"two"));
    assert_eq!(registry.rollback(1), Err(RegistryError::NoPrevious));
}

#[cfg(not(any(target_os = "linux", windows)))]
#[test]
fn unsupported_platform_fails_closed() {
    let cache = Cache::new();
    let registry = Registry::new(&cache.root, 16).unwrap();
    assert!(matches!(
        registry.prepare(digest(b"one")),
        Err(RegistryError::UnsupportedPlatform)
    ));
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn final_symlinks_are_not_followed() {
    #[cfg(target_os = "linux")]
    use std::os::unix::fs::symlink;
    #[cfg(windows)]
    use std::os::windows::fs::symlink_file as symlink;
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    let target = cache.root.join("target");
    fs::write(&target, b"abc").unwrap();
    cache.files.push(target.clone());
    let link = cache.root.join(format!("{}.gguf", abc.to_hex()));
    symlink(&target, &link).unwrap();
    cache.files.push(link);
    let registry = Registry::new(&cache.root, 10).unwrap();
    assert!(matches!(
        registry.prepare(abc),
        Err(RegistryError::Unavailable | RegistryError::InvalidFile)
    ));
    assert_eq!(fs::read(target).unwrap(), b"abc");
}

#[cfg(target_os = "linux")]
#[test]
fn fifo_is_rejected_without_waiting_for_a_writer() {
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    let fifo = cache.root.join(format!("{}.gguf", abc.to_hex()));
    assert!(
        std::process::Command::new("mkfifo")
            .arg(&fifo)
            .status()
            .unwrap()
            .success()
    );
    cache.files.push(fifo);
    let registry = Registry::new(&cache.root, 10).unwrap();
    assert!(matches!(
        registry.prepare(abc),
        Err(RegistryError::InvalidFile)
    ));
}

#[cfg(target_os = "linux")]
#[test]
fn verified_snapshot_seals_existing_bytes() {
    use std::io::Write;
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    cache.put_as(abc, b"abc");
    let registry = Registry::new(&cache.root, 10).unwrap();
    let candidate = registry.prepare(abc).unwrap();
    let mut protected = None;
    assert_eq!(
        registry.activate(candidate, 0, |snapshot| {
            protected = Some(snapshot.seal_for_native().unwrap());
            true
        }),
        Ok(1)
    );
    let sealed = protected.unwrap();
    assert!(sealed.digest() == abc);
    assert_eq!(fs::read(sealed.path()).unwrap(), b"abc");
    let mut writer = OpenOptions::new().write(true).open(sealed.path()).unwrap();
    assert!(writer.write_all(b"x").is_err());
    assert_eq!(fs::read(sealed.path()).unwrap(), b"abc");
}

#[cfg(target_os = "linux")]
#[test]
fn sealed_copies_reserve_budget_until_last_library_lease_drops() {
    let mut cache = Cache::new();
    let abc = ModelDigest::parse(ABC).unwrap();
    cache.put_as(abc, b"abc");
    let registry = Registry::with_budget(&cache.root, 10, 10).unwrap();
    let candidate = registry.prepare(abc).unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let first = candidate.snapshot.seal_for_native().unwrap();
    let first_path = first.path().to_owned();
    let first_weak = Arc::downgrade(&first._lease);
    let lease: Arc<dyn crate::inference::ModelLease> = first._lease.clone();
    let second = candidate.snapshot.seal_for_native().unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    assert!(matches!(
        candidate.snapshot.seal_for_native(),
        Err(RegistryError::BudgetExceeded)
    ));
    drop(first);
    assert_eq!(fs::read(&first_path).unwrap(), b"abc");
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    drop(second);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 3);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 3);
    drop(lease);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(first_weak.upgrade().is_none());
}

#[cfg(all(target_os = "linux", feature = "llama-cpp"))]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn synthetic_cache_candidate_loads_before_atomic_activation() {
    use crate::inference::{self, Configuration};
    let fixture = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    let bytes = fs::read(fixture).unwrap();
    let model_digest = digest(&bytes);
    let mut cache = Cache::new();
    let cached = cache.put_as(model_digest, &bytes);
    let registry = Registry::new(&cache.root, bytes.len()).unwrap();
    let candidate = registry.prepare(model_digest).unwrap();
    let mut loaded = None;
    let mut sealed_weak = None;
    assert_eq!(
        registry.activate(candidate, 0, |snapshot| {
            let sealed = snapshot.seal_for_native().unwrap();
            sealed_weak = Some(Arc::downgrade(&sealed._lease));
            // Test-only construction exercises the handoff without exposing a
            // public model admission bypass. Real use requires authority.
            let admitted = inference::AdmittedModel {
                path: sealed.path().into(),
                lease: sealed._lease.clone(),
                evaluated_prompt: None,
            };
            loaded = inference::load(&admitted, Configuration::default()).ok();
            loaded.is_some()
        }),
        Ok(1)
    );
    fs::write(cached, b"changed after preparation").unwrap();
    let mut model = loaded.unwrap();
    assert!(sealed_weak.as_ref().unwrap().upgrade().is_some());
    let first = model.generate("1", 4).unwrap();
    assert!(!first.is_empty());
    assert_eq!(first, model.generate("1", 4).unwrap());
    assert!(registry.view().unwrap().snapshot().unwrap().digest() == model_digest);

    let bad_bytes = b"GGUF\0invalid-technical-fixture";
    let bad_digest = digest(bad_bytes);
    cache.put_as(bad_digest, bad_bytes);
    let bad_candidate = registry.prepare(bad_digest).unwrap();
    let mut load_error = None;
    assert_eq!(
        registry.activate(bad_candidate, 1, |snapshot| {
            let bad_sealed = snapshot.seal_for_native().unwrap();
            let bad_admitted = inference::AdmittedModel {
                path: bad_sealed.path().into(),
                lease: bad_sealed._lease.clone(),
                evaluated_prompt: None,
            };
            load_error = inference::load(&bad_admitted, Configuration::default()).err();
            false
        }),
        Err(RegistryError::ValidationRejected)
    );
    assert_eq!(load_error, Some(inference::InferenceError::InvalidModel));
    let still_active = registry.view().unwrap();
    assert_eq!(still_active.revision(), 1);
    assert!(still_active.snapshot().unwrap().digest() == model_digest);
    assert_eq!(first, model.generate("1", 4).unwrap());
    let before_model_drop = registry.budget_status().unwrap().used_bytes;
    drop(model);
    assert!(sealed_weak.unwrap().upgrade().is_none());
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        before_model_drop - bytes.len()
    );
}
