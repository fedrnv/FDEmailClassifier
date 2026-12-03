"""Inspect synthetic metadata; this does not start a model."""
import fdemailclassifier as fdec

synthetic = '{"schema_version":"1","status":"unknown","topics":[],"priority":"unknown","security":{"spam":"unknown","phishing":"unknown","malware":"unknown"},"suggested_action":"review"}'
print(fdec.parse_result(synthetic)["status"])
