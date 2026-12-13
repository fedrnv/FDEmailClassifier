use super::*;

#[test]
fn shared_training_normalization_fixtures_match() {
    let value: serde_json::Value =
        serde_json::from_str(include_str!("normalization-fixtures-v1.json")).unwrap();
    assert_eq!(value["schema"], "fdec-email-normalization-fixtures/v1");
    for row in value["cases"].as_array().unwrap() {
        let email = match row["kind"].as_str().unwrap() {
            "fields" => from_fields(
                row["subject"].as_str().unwrap(),
                row["body"].as_str().unwrap(),
                if row["body_format"] == "html" {
                    BodyFormat::Html
                } else {
                    BodyFormat::Plain
                },
                Limits::default(),
            ),
            "mime" => from_mime(
                row["raw_mime"].as_str().unwrap().as_bytes(),
                Limits::default(),
            ),
            _ => panic!("unknown fixture kind"),
        }
        .unwrap();
        assert_eq!(email.subject(), row["expected_subject"].as_str().unwrap());
        assert_eq!(email.body(), row["expected_body"].as_str().unwrap());
    }
}

#[test]
fn mime_decodes_subject_and_normalizes_unicode_like_training() {
    assert_eq!(unicode_normalization::UNICODE_VERSION, (16, 0, 0));
    let raw = "Subject: =?UTF-8?Q?Cafe=CC=81?=\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n  Cafe\u{301}\n  works\twell ";
    let email = from_mime(raw.as_bytes(), Limits::default()).unwrap();
    assert_eq!(email.subject(), "Café");
    assert_eq!(email.body(), "Café works well");
    assert!(!email.subject_truncated());
    assert!(!email.body_truncated());
}

#[test]
fn mime_decodes_transfer_and_legacy_charsets_strictly() {
    let quoted = b"Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\nCaf=C3=A9";
    assert_eq!(from_mime(quoted, Limits::default()).unwrap().body(), "Café");
    let japanese = b"Content-Type: text/plain; charset=shift_jis\r\n\r\n\x82\xb1\x82\xf1\x82\xc9\x82\xbf\x82\xcd";
    assert_eq!(
        from_mime(japanese, Limits::default()).unwrap().body(),
        "こんにちは"
    );
    let missing_charset = b"Content-Type: text/plain\r\n\r\n\xc3\xa9";
    assert!(matches!(
        from_mime(missing_charset, Limits::default()),
        Err(EmailError::InvalidEncoding)
    ));
    let unknown_transfer = b"Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: unrecognized\r\n\r\nbody";
    assert!(matches!(
        from_mime(unknown_transfer, Limits::default()),
        Err(EmailError::InvalidEncoding)
    ));
}

#[test]
fn multipart_prefers_plain_and_excludes_attachments_and_nested_mail() {
    let raw = b"Subject: Synthetic\r\nContent-Type: multipart/mixed; boundary=outer\r\n\r\n--outer\r\nContent-Type: multipart/alternative; boundary=alt\r\n\r\n--alt\r\nContent-Type: text/html; charset=utf-8\r\n\r\n<p>html alternative</p>\r\n--alt\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nplain choice\r\n--alt--\r\n--outer\r\nContent-Type: text/plain; name=secret.txt\r\nContent-Disposition: attachment; filename=secret.txt\r\nContent-Transfer-Encoding: base64\r\n\r\n%%%ATTACHMENT%%%\r\n--outer\r\nContent-Type: message/rfc822\r\n\r\nSubject: nested\r\n\r\nnested secret\r\n--outer\r\nContent-Type: message/rfc822\r\nContent-Transfer-Encoding: base64\r\n\r\n%%%NESTED%%%\r\n--outer--\r\n";
    let email = from_mime(raw, Limits::default()).unwrap();
    assert_eq!(email.subject(), "Synthetic");
    assert_eq!(email.body(), "plain choice");
}

#[test]
fn html_is_inert_and_hidden_content_never_becomes_body() {
    let html = "<head>hidden head</head><p>Visible &amp; safe</p><script>hidden_script</script><style>hidden_style</style><iframe>hidden_frame</iframe><object>hidden_object</object><template>hidden_template</template><a href='https://invalid.example/private'>link</a><img src='https://invalid.example/x'>";
    let email = from_fields("subject", html, BodyFormat::Html, Limits::default()).unwrap();
    assert_eq!(email.body(), "Visible & safe link");
    let unterminated = from_fields(
        "",
        "before<script>hidden forever",
        BodyFormat::Html,
        Limits::default(),
    )
    .unwrap();
    assert_eq!(unterminated.body(), "before");
    let plain = from_fields(
        "",
        "<script>not html</script>",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    assert_eq!(plain.body(), "<script>not html</script>");
    let html_mime = b"Content-Type: text/html; charset=utf-8\r\n\r\n<p>visible &amp; safe</p><script>hidden</script>";
    assert_eq!(
        from_mime(html_mime, Limits::default()).unwrap().body(),
        "visible & safe"
    );
}

#[test]
fn truncation_is_explicit_and_never_splits_unicode() {
    let limits = Limits {
        subject_chars: 4,
        body_chars: 5,
        ..Limits::default()
    };
    let email = from_fields("abcdef", "é  abc def", BodyFormat::Plain, limits).unwrap();
    assert_eq!(email.subject(), "abcd");
    assert_eq!(email.body(), "é abc");
    assert!(email.subject_truncated());
    assert!(email.body_truncated());
    assert!(matches!(
        from_fields("", "prefix\0hidden", BodyFormat::Plain, limits),
        Err(EmailError::InvalidText)
    ));
    assert!(matches!(
        from_fields(
            "",
            "abcdef",
            BodyFormat::Plain,
            Limits {
                raw_bytes: 5,
                ..limits
            }
        ),
        Err(EmailError::InputTooLarge)
    ));
    assert!(matches!(
        from_fields(
            "",
            "body",
            BodyFormat::Plain,
            Limits {
                mime_parts: 0,
                ..limits
            }
        ),
        Err(EmailError::InvalidLimits)
    ));
}

#[test]
fn malformed_and_ambiguous_mime_fail_closed() {
    let duplicate = b"Subject: one\r\nSubject: two\r\n\r\nbody";
    assert!(matches!(
        from_mime(duplicate, Limits::default()),
        Err(EmailError::AmbiguousHeader)
    ));
    let duplicate_type = b"Content-Type: text/plain\r\nContent-Type: text/html\r\n\r\nbody";
    assert!(matches!(
        from_mime(duplicate_type, Limits::default()),
        Err(EmailError::AmbiguousHeader)
    ));
    let invalid_charset = b"Content-Type: text/plain; charset=not-a-charset\r\n\r\nbody";
    assert!(matches!(
        from_mime(invalid_charset, Limits::default()),
        Err(EmailError::InvalidEncoding)
    ));
    let invalid_transfer = b"Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\n%%%bad%%%";
    assert!(matches!(
        from_mime(invalid_transfer, Limits::default()),
        Err(EmailError::InvalidEncoding)
    ));
    let bad_control = b"Content-Type: text/plain; charset=utf-8\r\n\r\nprivate\x00body";
    assert!(matches!(
        from_mime(bad_control, Limits::default()),
        Err(EmailError::InvalidText)
    ));
    assert!(matches!(
        from_mime(b"", Limits::default()),
        Err(EmailError::EmptyInput)
    ));
}

#[test]
fn raw_mime_byte_limit_and_errors_keep_source_text_private() {
    let raw = b"Subject: FDEC023_SYNTHETIC_SUBJECT\r\n\r\nFDEC023_SYNTHETIC_BODY";
    let limits = Limits {
        raw_bytes: raw.len(),
        ..Limits::default()
    };
    let accepted = from_mime(raw, limits).unwrap();
    assert_eq!(accepted.subject(), "FDEC023_SYNTHETIC_SUBJECT");
    assert_eq!(accepted.body(), "FDEC023_SYNTHETIC_BODY");

    let Err(error) = from_mime(
        raw,
        Limits {
            raw_bytes: raw.len() - 1,
            ..limits
        },
    ) else {
        panic!("oversized MIME should be rejected");
    };
    assert_eq!(error, EmailError::InputTooLarge);
    assert_eq!(error.to_string(), "email input exceeds size limit");

    let invalid = b"Subject: FDEC023_SYNTHETIC_SUBJECT\r\n\r\nFDEC023_SYNTHETIC_BODY\0";
    let Err(error) = from_mime(invalid, Limits::default()) else {
        panic!("MIME with a body control character should be rejected");
    };
    assert_eq!(error, EmailError::InvalidText);
    assert_eq!(error.to_string(), "invalid email text");
    assert_eq!(format!("{error:?}"), "InvalidText");
}

#[test]
fn text_only_attachments_and_excess_parts_are_not_classified() {
    let attached = b"Content-Type: text/plain; name=attachment.txt\r\nContent-Disposition: attachment\r\n\r\nsecret";
    assert!(matches!(
        from_mime(attached, Limits::default()),
        Err(EmailError::EmptyBody)
    ));
    let multipart = b"Content-Type: multipart/mixed; boundary=x\r\n\r\n--x\r\nContent-Type: text/plain\r\n\r\none\r\n--x\r\nContent-Type: text/plain\r\n\r\ntwo\r\n--x--\r\n";
    let limits = Limits {
        mime_parts: 2,
        ..Limits::default()
    };
    assert!(matches!(
        from_mime(multipart, limits),
        Err(EmailError::MalformedMime | EmailError::StructureLimit)
    ));
    assert!(matches!(
        from_mime(
            multipart,
            Limits {
                mime_depth: 1,
                ..Limits::default()
            }
        ),
        Err(EmailError::StructureLimit | EmailError::MalformedMime)
    ));
    let many_headers = format!("{}\r\nbody", "X-Test: value\r\n".repeat(MAX_HEADERS + 1));
    assert!(matches!(
        from_mime(many_headers.as_bytes(), Limits::default()),
        Err(EmailError::StructureLimit)
    ));
    let many_lines = format!(
        "Subject: synthetic\r\n\r\n{}",
        "x\n".repeat(MAX_RAW_LINES + 1)
    );
    assert!(matches!(
        from_mime(many_lines.as_bytes(), Limits::default()),
        Err(EmailError::StructureLimit)
    ));
}
