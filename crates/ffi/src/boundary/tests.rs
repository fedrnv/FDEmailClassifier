use super::*;
use std::ptr;
static TEST_LOCK: Mutex<()> = Mutex::new(());

#[test]
fn inherited_process_identity_is_rejected_before_registry_lock() {
    let _serial = TEST_LOCK.lock().unwrap();
    let registry = REGISTRY.get_or_init(|| Mutex::new(Registry::default()));
    let guard = registry.lock().unwrap();
    let original = OWNER_PID.swap(std::process::id().wrapping_add(1), Ordering::AcqRel);
    let (send, receive) = std::sync::mpsc::channel();
    let thread = std::thread::spawn(move || {
        send.send(fdec_v1_handle_free(0)).unwrap();
    });
    let answer = receive.recv_timeout(std::time::Duration::from_secs(2));
    drop(guard);
    OWNER_PID.store(original, Ordering::Release);
    thread.join().unwrap();
    assert_eq!(answer, Ok(FDEC_UNAVAILABLE));
}

#[test]
fn versions_statuses_invalid_handles_and_panic_containment() {
    let _serial = TEST_LOCK.lock().unwrap();
    assert_eq!(fdec_v1_abi_version(), 1);
    assert_eq!(fdec_v1_handle_free(0), FDEC_OK);
    assert_eq!(fdec_v1_handle_free(u64::MAX), FDEC_INVALID_HANDLE);
    assert_eq!(fdec_v1_request_cancel(u64::MAX), FDEC_INVALID_HANDLE);
    let text = unsafe { std::ffi::CStr::from_ptr(fdec_v1_status_message(FDEC_INVALID_INPUT)) };
    assert_eq!(text.to_str().unwrap(), "invalid input");
    assert_eq!(boundary(|| panic!("synthetic panic")), FDEC_PANIC);
    let mut value = 99;
    assert_eq!(
        unsafe { fdec_v1_request_wait(u64::MAX, &mut value) },
        FDEC_INVALID_HANDLE
    );
    assert_eq!(value, 0);
    assert_eq!(
        unsafe { fdec_v1_request_wait(0, ptr::null_mut()) },
        FDEC_INVALID_ARGUMENT
    );
}

#[test]
fn registry_quota_nonreuse_and_overflow_are_bounded() {
    let mut registry = Registry::default();
    let mut handles = Vec::new();
    for _ in 0..MAX_RESULTS {
        handles.push(registry.insert(Entry::Result(None)).unwrap());
    }
    assert_eq!(
        registry.insert(Entry::Result(None)),
        Err(FDEC_RESOURCE_LIMIT)
    );
    registry.entries.remove(&handles[0]);
    let next = registry.insert(Entry::Result(None)).unwrap();
    assert!(next > *handles.last().unwrap());
    registry.entries.clear();
    registry.next = u64::MAX;
    assert_eq!(
        registry.insert(Entry::Result(None)),
        Err(FDEC_RESOURCE_LIMIT)
    );
    assert!(registry.entries.is_empty());
}

#[cfg(feature = "synthetic-fixtures")]
unsafe fn fixture(blocked: bool) -> FdecHandle {
    let mut handle = 0;
    assert_eq!(
        unsafe { fdec_test_v1_session_create(u32::from(blocked), &mut handle) },
        FDEC_OK
    );
    handle
}
#[cfg(feature = "synthetic-fixtures")]
unsafe fn fixed_submit(owner: FdecHandle) -> FdecHandle {
    let mut handle = 0;
    assert_eq!(
        unsafe {
            fdec_v1_submit_fields(
                owner,
                b"Synthetic subject".as_ptr(),
                17,
                b"Synthetic body".as_ptr(),
                14,
                0,
                1,
                &mut handle,
            )
        },
        FDEC_OK
    );
    handle
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
fn selected_result_copy_ownership_mime_and_invalid_inputs() {
    let _serial = TEST_LOCK.lock().unwrap();
    unsafe {
        let owner = fixture(false);
        let request = fixed_submit(owner);
        let mut result = 0;
        assert_eq!(fdec_v1_request_wait(request, &mut result), FDEC_OK);
        let mut repeated = 42;
        assert_eq!(fdec_v1_request_wait(request, &mut repeated), FDEC_CONSUMED);
        assert_eq!(repeated, 0);
        let mut len = 0;
        assert_eq!(fdec_v1_result_size(result, &mut len), FDEC_OK);
        let mut small = [0xA5; 2];
        let mut written = 0;
        assert_eq!(
            fdec_v1_result_copy_json(result, small.as_mut_ptr(), small.len(), &mut written),
            FDEC_BUFFER_TOO_SMALL
        );
        assert_eq!(small, [0xA5; 2]);
        assert_eq!(written, len);
        let mut bytes = vec![0; len];
        assert_eq!(
            fdec_v1_result_copy_json(result, bytes.as_mut_ptr(), len, &mut written),
            FDEC_OK
        );
        assert_eq!(written, len);
        let classification: fdemailclassifier_core::schema::Classification =
            serde_json::from_slice(&bytes).unwrap();
        assert_eq!(
            classification.schema_version,
            fdemailclassifier_core::schema::SchemaVersion::V1
        );
        assert_eq!(
            classification.topics,
            [fdemailclassifier_core::schema::Topic::Finance]
        );
        assert_eq!(fdec_v1_result_size(request, &mut len), FDEC_INVALID_HANDLE);
        assert_eq!(len, 0);
        assert_eq!(fdec_v1_request_cancel(result), FDEC_INVALID_HANDLE);
        assert_eq!(fdec_v1_handle_free(result), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(result), FDEC_INVALID_HANDLE);
        assert_eq!(fdec_v1_handle_free(request), FDEC_OK);

        let mut bad = 99;
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                ptr::null(),
                1,
                b"Synthetic body".as_ptr(),
                14,
                0,
                1,
                &mut bad
            ),
            FDEC_INVALID_ARGUMENT
        );
        assert_eq!(bad, 0);
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                [255].as_ptr(),
                1,
                b"Synthetic body".as_ptr(),
                14,
                0,
                1,
                &mut bad
            ),
            FDEC_INVALID_INPUT
        );
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                b"Synthetic subject".as_ptr(),
                17,
                b"Synthetic body".as_ptr(),
                14,
                2,
                1,
                &mut bad
            ),
            FDEC_INVALID_ARGUMENT
        );
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                b"Synthetic subject".as_ptr(),
                17,
                b"Synthetic body".as_ptr(),
                14,
                0,
                0,
                &mut bad
            ),
            FDEC_INVALID_LIMITS
        );
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                b"other".as_ptr(),
                5,
                b"Synthetic body".as_ptr(),
                14,
                0,
                1,
                &mut bad
            ),
            FDEC_INVALID_INPUT
        );
        assert_eq!(
            fdec_v1_submit_fields(
                owner,
                b"x".as_ptr(),
                usize::MAX,
                b"y".as_ptr(),
                1,
                0,
                1,
                &mut bad
            ),
            FDEC_INVALID_INPUT
        );

        let mime = b"Subject: Synthetic subject\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nSynthetic body";
        assert_eq!(
            fdec_v1_submit_mime(owner, mime.as_ptr(), mime.len(), 1, &mut bad),
            FDEC_OK
        );
        assert_eq!(fdec_v1_request_wait(bad, &mut result), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(result), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(bad), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(owner), FDEC_OK);
        assert!(REGISTRY.get().unwrap().lock().unwrap().entries.is_empty());
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
fn free_while_waiting_cancels_and_does_not_hold_registry_lock() {
    let _serial = TEST_LOCK.lock().unwrap();
    unsafe {
        let owner = fixture(true);
        let pending = fixed_submit(owner);
        let waiting = request(pending).unwrap();
        let thread = std::thread::spawn(move || {
            let mut result = 0;
            let status = fdec_v1_request_wait(pending, &mut result);
            (status, result)
        });
        let deadline = std::time::Instant::now() + std::time::Duration::from_secs(2);
        while waiting.pending.lock().unwrap().is_some() {
            assert!(std::time::Instant::now() < deadline);
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        assert_eq!(fdec_v1_handle_free(pending), FDEC_OK);
        assert_eq!(thread.join().unwrap(), (FDEC_CANCELLED, 0));
        assert_eq!(fdec_v1_handle_free(owner), FDEC_OK);
        drop(waiting);
        assert!(REGISTRY.get().unwrap().lock().unwrap().entries.is_empty());
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
fn result_quota_does_not_consume_request() {
    let _serial = TEST_LOCK.lock().unwrap();
    unsafe {
        let owner = fixture(false);
        let pending = fixed_submit(owner);
        let reservations: Vec<_> = (0..MAX_RESULTS)
            .map(|_| ResultReservation::new().unwrap())
            .collect();
        let mut result = 42;
        assert_eq!(
            fdec_v1_request_wait(pending, &mut result),
            FDEC_RESOURCE_LIMIT
        );
        assert_eq!(result, 0);
        drop(reservations);
        assert_eq!(fdec_v1_request_wait(pending, &mut result), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(result), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(pending), FDEC_OK);
        assert_eq!(fdec_v1_handle_free(owner), FDEC_OK);
        assert!(REGISTRY.get().unwrap().lock().unwrap().entries.is_empty());
    }
}
