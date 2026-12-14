// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
use fdemailclassifier_core::{
    runtime::selected::synthetic::{SyntheticSelectedSession, session},
    sdk_v1::{BodyFormat, ClassificationRequest, EmailLimits, Settings, from_fields},
};

fn print_result(session: &SyntheticSelectedSession, settings: Settings) {
    let result = ClassificationRequest::from(session.submit(settings).unwrap())
        .wait()
        .unwrap();
    println!("{}", serde_json::to_string(&result).unwrap());
}

fn main() {
    let [_, subject, body, missing_body, invalid_attempts, scenario]: [String; 6] =
        std::env::args().collect::<Vec<_>>().try_into().unwrap();
    let prepared = from_fields(&subject, &body, BodyFormat::Plain, EmailLimits::default()).unwrap();
    assert_eq!(prepared.subject(), "Synthetic subject");
    assert_eq!(prepared.body(), "Synthetic body");

    // The feature-gated worker owns its fixed message. Rust inputs are validated
    // through the public SDK before submitting through that fixed-input seam.
    if scenario == "cancel" {
        let blocked = session(true).unwrap();
        let request =
            ClassificationRequest::from(blocked.submit(Settings::new(1).unwrap()).unwrap());
        request.cancel();
        println!("{:?}", request.wait().unwrap_err());
        return;
    }
    assert_eq!(scenario, "classify");
    let live = session(false).unwrap();
    let settings = Settings::new(1).unwrap();
    print_result(&live, settings);

    let Err(error) = Settings::new(invalid_attempts.parse().unwrap()) else {
        panic!("invalid attempts were accepted");
    };
    println!("{error:?}");
    print_result(&live, settings);

    let Err(error) = from_fields(
        &subject,
        &missing_body,
        BodyFormat::Plain,
        EmailLimits::default(),
    ) else {
        panic!("missing body was accepted");
    };
    println!("{error:?}");
    print_result(&live, settings);
}
