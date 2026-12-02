// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Private, explicit verification: inputs arrive only on standard input.

use fdemailclassifier_core::models::selected::manifest::ManifestSelection;
use std::io::Read;

#[test]
#[ignore = "requires a private consent authority and original manifest and description on stdin"]
fn original_manifest_authenticates_and_binds_selected_models() {
    let mut input = Vec::new();
    std::io::stdin()
        .lock()
        .take(1_200_000)
        .read_to_end(&mut input)
        .unwrap();
    assert!(input.len() >= 40);
    let key: [u8; 32] = input[..32].try_into().unwrap();
    let length = usize::try_from(u64::from_le_bytes(input[32..40].try_into().unwrap())).unwrap();
    assert!((1..=1_048_576).contains(&length));
    let end = 40usize.checked_add(length).unwrap();
    assert!(end < input.len() && input.len() - end <= 65_536);
    let selected =
        ManifestSelection::from_authenticated_manifest(&input[40..end], &key, &input[end..], "und")
            .expect("original manifest authentication failed");
    assert_eq!(
        selected.identities().provider_833.to_hex(),
        "7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734"
    );
    assert_eq!(
        selected.identities().provider_1234.to_hex(),
        "af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f"
    );
    assert_eq!(
        selected.identities().base_encoder.to_hex(),
        "6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e"
    );
}
