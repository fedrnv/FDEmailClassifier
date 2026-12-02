"""Compare only synthetic shared fixtures with the accepted training normalizer."""
import json
import sys
import unicodedata
from pathlib import Path

root = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(root / "training" / "scripts"))
from normalize_email import normalize_row  # noqa: E402

if unicodedata.unidata_version != "16.0.0":
    raise SystemExit("Training fixture requires Unicode 16.0.0")
fixture = json.loads((root / "crates/core/src/email/normalization-fixtures-v1.json").read_text(encoding="utf-8"))
if fixture["schema"] != "fdec-email-normalization-fixtures/v1":
    raise SystemExit("Unexpected fixture version")
for case in fixture["cases"]:
    row = ({"raw_mime": case["raw_mime"]} if case["kind"] == "mime" else
           {"subject": case["subject"], "body": case["body"], "body_format": case["body_format"]})
    _, subject, body, _ = normalize_row(row)
    if subject != case["expected_subject"] or body != case["expected_body"]:
        raise SystemExit("Synthetic normalization fixture mismatch")
print(f"PASS: {len(fixture['cases'])} synthetic Unicode 16 training fixtures")
