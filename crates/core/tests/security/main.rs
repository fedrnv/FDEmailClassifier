// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use fdemailclassifier_core::email::{BodyFormat, EmailError, Limits, from_fields};

#[test]
fn html_keeps_visible_text_without_active_content_or_resource_attributes() {
    let html = concat!(
        "<style>fixture stylesheet</style>",
        "<script>fixture script text</script>",
        "<img src='https://example.invalid/fixture-marker'>",
        "<p>Synthetic notice &amp; receipt</p>",
    );
    let prepared = from_fields("Fixture", html, BodyFormat::Html, Limits::default())
        .expect("visible fixture text should survive preparation");

    assert_eq!(prepared.subject(), "Fixture");
    assert_eq!(prepared.body(), "Synthetic notice & receipt");
}

#[test]
fn invalid_message_omits_synthetic_addresses_from_diagnostics() {
    let subject = "sender@example.invalid";
    let body = "Contact recipient@example.invalid\0";
    let Err(error) = from_fields(subject, body, BodyFormat::Plain, Limits::default()) else {
        panic!("invalid text should be rejected");
    };

    assert_eq!(error, EmailError::InvalidText);
    assert_eq!(error.to_string(), "invalid email text");
    assert_eq!(format!("{error:?}"), "InvalidText");
}
