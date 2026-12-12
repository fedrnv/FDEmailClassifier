// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Offline SDK input/configuration sample; model admission belongs to the host.
use fdemailclassifier_core::sdk_v1::{
    BodyFormat, Classification, Classifier, EmailLimits, Error, Limits, ModelConfiguration,
    ModelProfile, PreparedEmail, Settings, from_fields,
};
use std::time::Duration;

// These public signatures compile without a model, HTTP service or async framework.
fn classify(client: &Classifier, email: PreparedEmail) -> Result<Classification, Error> {
    client.classify(email)
}

async fn classify_async(
    client: &Classifier,
    email: PreparedEmail,
) -> Result<Classification, Error> {
    client.submit(email)?.await
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let _email = from_fields(
        "Synthetic subject",
        "Synthetic body",
        BodyFormat::Plain,
        EmailLimits::default(),
    )?;
    let _limits = Limits::new(2, Duration::from_secs(30), Duration::from_secs(60))?;
    let _settings = Settings::new(1)?;
    let _model = ModelConfiguration::default();
    let _profile = ModelProfile::FULL;
    let _ = (classify, classify_async);
    println!(
        "Rust SDK v1: synthetic input and bounded configuration validated. Model admission is required for inference."
    );
    Ok(())
}
