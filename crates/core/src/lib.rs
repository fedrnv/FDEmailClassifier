// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Local-first email classification core.
//!
//! Versioned advisory classification contract and an optional local CPU backend.
//! Model-package admission and the classification engine remain separate work.

pub mod classifier;
pub mod email;
pub mod inference;
pub mod models;
pub mod runtime;
pub mod schema;
