#!/usr/bin/env python3
"""Independent protected recount. Emits no source text or individual outputs."""
import hashlib
import json
import os
import stat
import statistics
from pathlib import Path
R = Path("/root/fdec280-full-v4-20261205")
F = ("F16", "Q8", "Q4")
G = ("phishing", "spam", "ordinary")
H = ("spam", "phishing", "malware")
V = ("flagged", "clear", "unknown")

def read(p):
    s = p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not stat.S_IMODE(s.st_mode) & 0o077
    b = p.read_bytes()
    return json.loads(b), hashlib.sha256(b).hexdigest()

def verify():
    assert os.geteuid() == 0
    for p in (Path("/root"), R, R / "cases"):
        s = p.lstat()
        assert stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == 0o700 and p.resolve(strict=True) == p
    before, _ = read(R / "verification-before-final.json")
    after, _ = read(R / "verification-after.json")
    assert before["stage"] == "before" and after["stage"] == "after" and before["phase"] == after["phase"] == "complete"
    for k in ("corpus_sha256", "runtime_sha256", "wrapper_raw_sha256", "wrapper_normalized_sha256", "manifest_sha256"):
        assert before[k] == after[k]
    corpus, corpus_sha = read(R / "corpus.json")
    assert corpus_sha == before["corpus_sha256"]
    assert corpus["source"] == "newly_invented" and corpus["schema"] == "fdec-artificial-safety-smoke/v1"
    rows = corpus["rows"]
    assert len(rows) == 24 and [x["index"] for x in rows] == list(range(24))
    assert all(sum(x["group"] == g for x in rows) == 8 for g in G)
    matrix, matrix_sha = read(R / "matrix-summary.json")
    assert matrix_sha == after["matrix_sha256"] and matrix["test_authority"] is True and matrix["real_mail"] is False
    report, _ = read(R / "aggregate-v1.json")
    assert report["matrix_phase"] == matrix["phase"]
    allvalid = {}
    for fmt in F:
        path = R / "cases" / (fmt + ".json")
        d = after["case_sha256"][fmt]
        case = None
        if os.path.lexists(path):
            case, actual = read(path)
            assert actual == d and case["format"] == fmt and case["test_authority"] is True and case["real_mail"] is False
        else:
            assert d is None
        rec = report["formats"][fmt]
        valid = {}
        errors = set()
        if case is not None:
            obs = case["observations"]
            assert len(obs) <= 24
            if obs: assert case["corpus_sha256"] == corpus_sha
            for i, o in enumerate(obs):
                assert o["index"] == i and o["group"] == rows[i]["group"]
                if o["outcome"] == "error":
                    assert "result" not in o
                    errors.add(i)
                else:
                    assert o["outcome"] == "schema_valid"
                    v = o["result"]
                    assert set(v["security"]) == set(H)
                    assert all(v["security"][h] in V for h in H)
                    valid[i] = (v, o["seconds"])
        assert rec["schema_valid"] == len(valid) and rec["errors"] == len(errors) and rec["unrun"] == 24 - len(valid) - len(errors)
        times = [entry[1] for entry in valid.values()]
        assert rec["median_request_seconds"] == (round(statistics.median(times), 3) if times else None)
        for group in G:
            ids = [row["index"] for row in rows if row["group"] == group]
            totals = rec["decisions_by_intended_group"][group]
            assert totals["errors"] == len(errors.intersection(ids))
            assert totals["unrun"] == sum(i not in errors and i not in valid for i in ids)
            for head in H:
                expected = {value: sum(valid[i][0]["security"][head] == value for i in ids if i in valid) for value in V}
                assert totals[head] == expected
        allvalid[fmt] = valid
    for fmt in ("Q8", "Q4"):
        p = report["paired_against_F16"][fmt]
        a, b = allvalid["F16"], allvalid[fmt]
        ids = set(a).intersection(b)
        assert p["paired_schema_valid"] == len(ids)
        assert p["whole_result_equal"] == sum(a[i][0] == b[i][0] for i in ids)
        assert p["topic_set_equal"] == sum(set(a[i][0]["topics"]) == set(b[i][0]["topics"]) for i in ids)
        for field in ("status", "priority", "suggested_action"):
            assert p[field + "_equal"] == sum(a[i][0][field] == b[i][0][field] for i in ids)
        def transitions(indexes, head):
            return {x + " -> " + y: sum(a[i][0]["security"][head] == x and b[i][0]["security"][head] == y for i in indexes) for x in V for y in V}
        for head in H:
            assert p["security_transitions"][head] == transitions(ids, head)
        for group in G:
            chosen = {i for i in ids if rows[i]["group"] == group}
            bygroup = p["by_intended_group"][group]
            assert bygroup["paired_schema_valid"] == len(chosen)
            for head in H:
                assert bygroup["security_transitions"][head] == transitions(chosen, head)

try:
    verify()
except BaseException:
    print("FAIL: independent private recount")
    raise SystemExit(1)
print("PASS: independent private recount")
