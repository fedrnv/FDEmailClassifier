#!/usr/bin/env python3
"""Independent protected scorer; print only PASS/FAIL."""
import hashlib
import json
import math
import os
import stat
import struct
from pathlib import Path
R = Path("/root/fdec281-security-20261205")
O = Path("/root/fdec280-full-v4-20261205")
F = ("F16", "Q8", "Q4")
G = ("phishing", "spam", "ordinary")
H = ("spam", "phishing")
REASONS = ("clear", "flagged", "unsupported", "unmeasured", "outside_validation_range", "uncertain_band")

def read(p):
    s = p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not stat.S_IMODE(s.st_mode) & 0o077
    return p.read_bytes()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def obj(p):
    return json.loads(read(p))
def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]
def head(data):
    n = struct.unpack_from("<Q", data)[0]
    h = json.loads(data[8:8+n])
    assert h["bias"] == {"dtype":"F32","shape":[1],"data_offsets":[0,4]}
    assert h["weight"] == {"dtype":"F32","shape":[1,1024],"data_offsets":[4,4100]}
    assert len(data) == 8+n+4100
    values = struct.unpack("<1025f", data[8+n:])
    assert all(math.isfinite(x) for x in values)
    return values[0], values[1:]
def score(features, bias, weights):
    v = 0.0
    for w,x in zip(weights,features):
        v = f32(v + f32(w*x))
    v = f32(v+bias)
    assert math.isfinite(v)
    return v
def decide(c, name, value):
    assert c["schema"] == "fdec-margin-calibration/v1"
    assert c["score_kind"] == "binary-logit-margin/v1"
    assert c["fit_role"] == "validation-only" and c["probabilities_estimated"] is False
    p = c["policies"].get("und", {}).get("security:"+name)
    if p is None or p["status"] == "unsupported": return "unsupported"
    assert p["status"] == "supported" and p["reason"] == "empirical_tails"
    if not math.isfinite(value) or abs(value)>1000000.0: return "unmeasured"
    if value<p["minimum"] or value>p["maximum"]: return "outside_validation_range"
    if p["negative_cut"] is not None and value<=p["negative_cut"]: return "clear"
    if p["positive_cut"] is not None and value>=p["positive_cut"]: return "flagged"
    return "uncertain_band"
def check():
    assert os.geteuid()==0
    for p in (Path("/root"),R,R/"cases",O,O/"cases"):
        s=p.lstat()
        assert stat.S_ISDIR(s.st_mode) and s.st_uid==0 and stat.S_IMODE(s.st_mode)==0o700 and p.resolve(strict=True)==p
    before=obj(R/"verified-before.json"); after=obj(R/"verified-after.json")
    assert before["stage"]=="before" and after["stage"]=="after" and before["phase"]==after["phase"]=="complete"
    for k in ("corpus_sha256","binary_corpus_sha256","case_sha256","manifest_sha256","runtime_sha256","wrapper_sha256"):
        assert before[k]==after[k]
    corpus_bytes=read(O/"corpus.json")
    assert sha(corpus_bytes)==before["corpus_sha256"]
    corpus=json.loads(corpus_bytes)
    assert corpus["source"]=="newly_invented" and corpus["schema"]=="fdec-artificial-safety-smoke/v1"
    rows=corpus["rows"]
    assert len(rows)==24 and [r["index"] for r in rows]==list(range(24))
    assert all(sum(r["group"]==g for r in rows)==8 for g in G)
    assert sha(read(R/"corpus.bin"))==before["binary_corpus_sha256"]
    summary=obj(R/"reason-aggregate.json")
    assert summary["phase"]=="complete" and summary["real_mail"] is False and summary["production_guard_executed"] is False
    for fmt in F:
        mbytes=read(O/("cache-"+fmt)/"manifest.bin")
        assert sha(mbytes)==before["manifest_sha256"][fmt]
        manifest=json.loads(mbytes)
        entries={x["path"]:x for x in manifest["files"]}
        heads={}
        for name in H:
            entry=entries["security/"+name+"/model.safetensors"]
            data=read(O/("cache-"+fmt)/(entry["sha256"]+".safetensors"))
            assert sha(data)==entry["sha256"] and len(data)==entry["size"]
            bias,weights=head(data)
            ce=entries["security/"+name+"/calibration.json"]
            cb=read(O/("cache-"+fmt)/(ce["sha256"]+".json"))
            assert sha(cb)==ce["sha256"] and len(cb)==ce["size"]
            calibration=json.loads(cb)
            assert calibration["model"]["sha256"]==entry["sha256"]
            heads[name]=(bias,weights,calibration)
        casebytes=read(O/"cases"/(fmt+".json"))
        assert sha(casebytes)==before["case_sha256"][fmt]
        case=json.loads(casebytes)
        assert case["format"]==fmt and case["phase"]=="complete" and case["corpus_sha256"]==before["corpus_sha256"]
        observations=case["observations"]
        assert len(observations)==24
        featurebytes=read(R/("features-"+fmt+".bin"))
        extraction=obj(R/("encoder-"+fmt+".json"))
        assert extraction["format"]==fmt and extraction["inputs"]==24 and extraction["real_mail"] is False
        assert extraction["production_guard_executed"] is False
        assert extraction["corpus_sha256"]==before["corpus_sha256"]
        assert extraction["binary_corpus_sha256"]==before["binary_corpus_sha256"]
        assert sha(featurebytes)==extraction["features_sha256"]
        assert featurebytes[:8]==b"FDSEC01\0" and len(featurebytes)==16+24*1024*4
        assert struct.unpack_from("<II",featurebytes,8)==(24,1024)
        counts={g:{h:{r:0 for r in REASONS} for h in H} for g in G}
        mismatches={g:{h:0 for h in H} for g in G}
        for i in range(24):
            group=rows[i]["group"]; observation=observations[i]
            assert observation["index"]==i and observation["group"]==group and observation["outcome"]=="schema_valid"
            features=struct.unpack_from("<1024f",featurebytes,16+i*1024*4)
            assert all(math.isfinite(x) for x in features)
            for name in H:
                bias,weights,calibration=heads[name]
                reason=decide(calibration,name,score(features,bias,weights))
                counts[group][name][reason]+=1
                expected=reason if reason in ("clear","flagged") else "unknown"
                if observation["result"]["security"][name]!=expected: mismatches[group][name]+=1
        result=summary["formats"][fmt]
        assert result["inputs"]==24 and result["counts"]==counts and result["mismatches"]==mismatches
try:
    check()
except BaseException:
    print("FAIL: independent security reason recount")
    raise SystemExit(1)
print("PASS: independent security reason recount")
