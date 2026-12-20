# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Exercise the installed SDK against a fitted model and isolated signer."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import tempfile
import time

import fdemailclassifier as fdec

from corpus import corpus

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "training" / "inbox-topics"))
from fit import DESCRIPTION, TRAIN, encoded, fit

TOPIC_PURPOSE = "fdfiles-private-topic-classification/v1"
CONFIG = dict(context_tokens=512, threads=1, queue_capacity=1,
              request_timeout_seconds=2, startup_timeout_seconds=3)
WARMUP = (
    ("Project presentation", "Our colleague will deliver the sprint roadmap.", False),
    ("Скидка и экономия", "<p>Купон закончится завтра.</p>", True),
    ("Well, perhaps", "Could it be?", False),
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def authority(artifact, directory, *, purpose=TOPIC_PURPOSE):
    """Issue only for this owned synthetic installation, then discard the key."""
    installation = secrets.token_hex(32)
    grant_id = secrets.token_hex(32)
    now = int(time.time())
    manifest_digest = digest(artifact)
    contract_digest = digest(DESCRIPTION)
    with tempfile.TemporaryDirectory(dir=directory) as private:
        key = Path(private) / "key.pem"
        message = Path(private) / "signing-input"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", key], check=True)
        pub = subprocess.check_output(["openssl", "pkey", "-in", key, "-pubout", "-outform", "DER"])
        if pub[:-32] != bytes.fromhex("302a300506032b6570032100"):
            raise ValueError("unexpected issuer format")

        def sign(schema, value):
            payload = encoded(dict(schema=schema, **value))
            message.write_bytes(schema.encode() + b"\0" + payload)
            signature = subprocess.check_output([
                "openssl", "pkeyutl", "-inkey", key, "-sign", "-rawin", "-in", message,
            ])
            return payload, signature

        grant, grant_signature = sign("fdec-private-use-grant/v2", dict(
            manifest_sha256=manifest_digest, description_sha256=contract_digest,
            installation_sha256=installation, grant_id=grant_id,
            evidence_sha256=digest(b"fdec-compact-topics-isolated-measurement/v1"),
            purpose=purpose, languages=["und"], not_before=now - 1, not_after=now + 300,
        ))

        def use(revision, revoked):
            status, status_signature = sign("fdec-private-use-status/v1", dict(
                installation_sha256=installation, revision=revision, issued_at=now,
                expires_at=now + 300, revoked_grants=revoked,
            ))
            return dict(
                issuer_public_key=pub[-32:], manifest_sha256=manifest_digest,
                description_sha256=contract_digest, installation_sha256=installation,
                grant=grant, grant_signature=grant_signature, status=status,
                status_signature=status_signature, status_sha256=digest(status),
                minimum_status_revision=revision, now_utc_seconds=now,
                maximum_status_age_seconds=300, maximum_grant_lifetime_seconds=301,
            )

        return use(1, []), use(2, [grant_id])


def check_result(result):
    if (result["schema_version"] != "1" or result["priority"] != "unknown"
            or result["suggested_action"] != "review"
            or result["security"] != dict(spam="unknown", phishing="unknown", malware="unknown")
            or len(result["topics"]) > 1
            or result["status"] != ("classified" if result["topics"] else "abstained")):
        raise ValueError("invalid topic-only envelope")


def classify(session, candidate, signed, subject, body, html):
    request = session.submit_bound(subject, body, signed, html=html)
    result = request.wait().bind(subject, body, candidate, signed, request=request, html=html)
    parsed = fdec.parse_result(result.classification_json(signed))
    check_result(parsed)
    return parsed


def expect_error(error, operation):
    try:
        operation()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def check_controls(session, candidate, signed, revoked, artifact):
    subject, body, _ = WARMUP[0]
    expect_error(fdec.BusyError, lambda: fdec.prepare_compact_topics_candidate(artifact, signed))

    request = session.submit_bound(subject, body, signed)
    expect_error(fdec.InvalidInputError, lambda: request.wait().bind(
        subject, body, candidate, signed, request=request, html=True))

    request = session.submit_bound(subject, body, signed)
    pending = request.wait()
    other = session.submit_bound(subject, body, signed)
    other.wait()
    expect_error(fdec.InvalidInputError, lambda: pending.bind(
        subject, body, candidate, signed, request=other))

    request = session.submit_bound(subject, body, signed)
    pending = request.wait()
    request.cancel()
    expect_error(fdec.CancelledError, lambda: pending.bind(
        subject, body, candidate, signed, request=request))

    request = session.submit_bound(subject, body, signed)
    bound = request.wait().bind(subject, body, candidate, signed, request=request)
    expect_error(fdec.ModelUnavailableError, lambda: bound.classification_json(revoked))
    expect_error(fdec.ModelUnavailableError, lambda: session.submit_bound(subject, body, signed))


def check_admission(artifact, signed, directory):
    expect_error(fdec.ModelUnavailableError,
                 lambda: fdec.prepare_compact_topics_candidate(artifact + b" ", signed))
    wrong_purpose, _ = authority(artifact, directory, purpose="fdfiles-private-classification/v1")
    expect_error(fdec.ModelUnavailableError,
                 lambda: fdec.prepare_compact_topics_candidate(artifact, wrong_purpose))
    invalid = json.loads(artifact)
    invalid["features"].append(invalid["features"][0])
    malformed = encoded(invalid)
    malformed_use, _ = authority(malformed, directory)
    expect_error(fdec.ModelUnavailableError,
                 lambda: fdec.prepare_compact_topics_candidate(malformed, malformed_use))


def measure(artifact, cases, signed, revoked, verify):
    start = time.perf_counter_ns()
    candidate = fdec.prepare_compact_topics_candidate(artifact, signed)
    session = candidate.start_host_controlled(signed, **CONFIG)
    start_ns = time.perf_counter_ns() - start
    try:
        warmup = []
        for subject, body, html in WARMUP:
            signed = dict(signed, now_utc_seconds=int(time.time()))
            start = time.perf_counter_ns()
            classify(session, candidate, signed, subject, body, html)
            warmup.append(time.perf_counter_ns() - start)
        results = []
        for case in cases:
            signed = dict(signed, now_utc_seconds=int(time.time()))
            start = time.perf_counter_ns()
            try:
                result = classify(session, candidate, signed,
                                  case["subject"], case["body"], case["html"])
            except Exception as error:
                elapsed_ns = time.perf_counter_ns() - start
                outcome = dict(error=type(error).__name__)
            else:
                elapsed_ns = time.perf_counter_ns() - start
                outcome = dict(status=result["status"], topics=result["topics"])
            results.append(dict(id=case["id"], expected=case["expected"],
                                elapsed_ns=elapsed_ns, **outcome))
        controls = "not-run"
        if verify:
            try:
                check_controls(session, candidate, signed, revoked, artifact)
            except Exception as error:
                controls = type(error).__name__
            else:
                controls = "pass"
        return start_ns, warmup, results, controls
    finally:
        session.close()


def summarize(results):
    totals = Counter()
    category_matches = Counter()
    for entry in results:
        if "error" in entry:
            totals["errors"] += 1
            continue
        topics = entry["topics"]
        expected = entry["expected"]
        if expected is not None and topics == [expected]:
            totals["correct_topic"] += 1
            category_matches[expected] += 1
        elif expected is None and not topics:
            totals["correct_abstention"] += 1
        elif not topics:
            totals["unexpected_abstention"] += 1
        else:
            totals["wrong_topic"] += 1
    return dict(totals), dict(category_matches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", required=True, type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    args.workdir.mkdir(mode=0o700)
    artifact = fit()
    cases = corpus()
    signed, revoked = authority(artifact, args.workdir)
    if args.verify:
        check_admission(artifact, signed, args.workdir)
    start_ns, warmup, results, controls = measure(artifact, cases, signed, revoked, args.verify)
    totals, category_matches = summarize(results)
    maximum_ns = max(entry["elapsed_ns"] for entry in results)
    total_ns = sum(entry["elapsed_ns"] for entry in results)
    passed = (not totals.get("errors") and maximum_ns <= 150_000_000
              and total_ns <= 60_000_000 * len(results))
    quality = set(category_matches) == set(TRAIN) and totals.get("correct_abstention", 0) > 0
    evidence = dict(
        schema="fdec-inbox-vps-benchmark/v1", model_sha256=digest(artifact),
        model_bytes=len(artifact), feature_description_sha256=digest(DESCRIPTION),
        native_extension_sha256=digest(Path(fdec._native.__file__).read_bytes()),
        training_sha256=digest(encoded(TRAIN)), training_examples=sum(map(len, TRAIN.values())),
        corpus_sha256=digest(encoded(cases)), count=len(results),
        min_combined_input_bytes=min(len((c["subject"] + c["body"]).encode()) for c in cases),
        max_combined_input_bytes=max(len((c["subject"] + c["body"]).encode()) for c in cases),
        configuration=CONFIG, platform=platform.platform(), python=platform.python_version(),
        cpu_affinity=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(signed["now_utc_seconds"])),
        prepare_and_start_ns=start_ns, warmup_ns=warmup, totals=totals,
        category_matches=category_matches, quality_scenario_pass=quality, maximum_ns=maximum_ns,
        total_ns=total_ns, mean_ns=total_ns / len(results), passed=passed, controls=controls,
        samples=results,
    )
    print(json.dumps(evidence, sort_keys=True, indent=2))
    return 0 if passed and (quality and controls == "pass" or not args.verify) else 1


if __name__ == "__main__":
    raise SystemExit(main())
