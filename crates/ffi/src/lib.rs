// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Versioned C ABI for host-controlled, bounded local classification.
//! See the crate README and generated `include/fdemailclassifier.h`.
#![doc = include_str!("../README.md")]
#[allow(unsafe_code)]
mod boundary;
pub use boundary::*;
