# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Focused checks against the installed compact-topic SDK."""

import os
from pathlib import Path
import shutil
import sys

import pytest

import fdemailclassifier as fdec

BENCHMARK = Path(__file__).resolve().parents[3] / "benchmarks" / "inbox-topics"
sys.path.insert(0, str(BENCHMARK))
try:
    from run import WARMUP, authority, check_admission, check_controls, classify, fit
finally:
    sys.path.remove(str(BENCHMARK))


@pytest.mark.skipif(not shutil.which("openssl"), reason="isolated fixture needs OpenSSL")
@pytest.mark.skipif(os.name not in ("nt", "posix") or
                    not hasattr(fdec._native, "prepare_compact_topics_candidate"),
                    reason="compact topics platform unavailable")
def test_compact_topics_preserve_host_contract(tmp_path):
    artifact = fit()
    signed, revoked = authority(artifact, tmp_path)
    check_admission(artifact, signed, tmp_path)
    candidate = fdec.prepare_compact_topics_candidate(artifact, signed)
    session = candidate.start_host_controlled(signed)
    try:
        assert classify(session, candidate, signed, *WARMUP[0])["topics"] == ["work"]
        assert classify(session, candidate, signed, *WARMUP[2])["topics"] == []
        check_controls(session, candidate, signed, revoked, artifact)
    finally:
        session.close()
