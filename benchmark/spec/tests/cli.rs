// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::path::Path;
use std::process::Command;

const AUTHORITY_PIN: &str = "46d355aa33b575f946264ba553888df8a375cde0fef539c8c668b905782c36f4";

#[test]
fn cli_emits_only_acceptance_or_static_rejection() {
    let directory = Path::new(env!("CARGO_MANIFEST_DIR")).join("../fixtures/spec-v1");
    let authority = directory.join("authority.json");
    let target = format!("{:064x}", 103);
    let output = Command::new(env!("CARGO_BIN_EXE_fdemailclassifier-benchmark-spec"))
        .arg(directory.join("corpus.json"))
        .arg(&authority)
        .args([AUTHORITY_PIN, &target, "software_fixture"])
        .output()
        .unwrap();
    assert!(output.status.success());
    assert_eq!(output.stdout, b"accepted\n");
    assert!(output.stderr.is_empty());

    let output = Command::new(env!("CARGO_BIN_EXE_fdemailclassifier-benchmark-spec"))
        .arg(directory.join("private-value-must-not-be-echoed.json"))
        .arg(authority)
        .args([AUTHORITY_PIN, &target, "software_fixture"])
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
    assert_eq!(output.stderr, b"unreadable_input\n");
}
