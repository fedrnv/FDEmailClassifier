// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Fail closed before using the host interface in an inherited process.
//!
//! The marker is initialized at ELF load time, not lazily on first use: a
//! different runtime can initialize the shared budget before the host API is
//! called. A missing initializer is an error, never permission to proceed.

use std::sync::atomic::{AtomicU32, Ordering};

static ORIGIN: AtomicU32 = AtomicU32::new(0);

unsafe extern "C" {
    fn getpid() -> i32;
}

extern "C" fn initialize_origin() {
    // SAFETY: Linux getpid has no arguments or preconditions, does not acquire
    // application locks, and is safe during ELF initialization. Do not call
    // the allocator, runtime, user code or std initialization here.
    let pid = unsafe { getpid() };
    if pid > 0 {
        ORIGIN.store(pid as u32, Ordering::Release);
    }
}

// SAFETY: ELF .init_array entries have this function-pointer ABI. Linux's
// loader invokes the function once when this image is loaded. #[used] keeps
// the entry in the object; a missing entry still fails closed at the check.
#[used]
#[unsafe(link_section = ".init_array")]
static INIT_ORIGIN: extern "C" fn() = initialize_origin;

pub(super) fn is_origin() -> bool {
    let origin = ORIGIN.load(Ordering::Acquire);
    origin != 0 && origin == std::process::id()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::models::RegistryError;
    use crate::runtime::selected::quantized_host_v1::HostRegistry;
    use std::path::Path;
    use std::sync::Arc;
    use std::time::{Duration, Instant};

    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn kill(pid: i32, signal: i32) -> i32;
        fn _exit(status: i32) -> !;
    }

    fn wait_child(child: i32) {
        let deadline = Instant::now() + Duration::from_secs(10);
        let mut status = 0;
        loop {
            let result = unsafe { waitpid(child, &mut status, 1) };
            if result == child {
                break;
            }
            assert_eq!(result, 0);
            if Instant::now() >= deadline {
                unsafe {
                    kill(child, 9);
                    waitpid(child, &mut status, 0);
                }
                panic!("fork test timed out");
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        assert_eq!(status, 0);
    }

    #[test]
    fn host_origin_loaded_and_denies_child_before_global_lock() {
        assert!(is_origin());
        // Simulate any preexisting runtime having retained the global budget
        // mutex. The child has never called HostRegistry before the fork.
        let budget = crate::runtime::GLOBAL_BUDGET
            .get_or_init(|| Arc::new(crate::runtime::Budget::default()));
        let held = budget.0.lock().unwrap();
        let child = unsafe { fork() };
        assert!(child >= 0);
        if child == 0 {
            let denied = matches!(
                HostRegistry::new(Path::new("/"), 1, 1),
                Err(RegistryError::Unavailable)
            );
            unsafe { _exit(if denied { 0 } else { 1 }) }
        }
        wait_child(child);
        drop(held);
    }

    #[test]
    fn host_origin_missing_marker_fails_closed() {
        let child = unsafe { fork() };
        assert!(child >= 0);
        if child == 0 {
            ORIGIN.store(std::process::id(), Ordering::Release);
            let initialized = is_origin();
            ORIGIN.store(0, Ordering::Release);
            let denied = matches!(
                HostRegistry::new(Path::new("/"), 1, 1),
                Err(RegistryError::Unavailable)
            );
            unsafe { _exit(if initialized && denied { 0 } else { 1 }) }
        }
        wait_child(child);
    }

    #[cfg(not(fdec_private_shared_guard))]
    #[test]
    fn host_default_tuple_guard_denies() {
        let digest = "0".repeat(64);
        assert!(!crate::inference::test_shared_tuple_guard(&digest, None, 2));
        assert!(!crate::inference::test_shared_tuple_guard(
            &digest,
            Some(&digest),
            0
        ));
        assert!(!crate::inference::test_shared_tuple_guard(
            &digest,
            Some(&digest),
            1
        ));
    }
}
