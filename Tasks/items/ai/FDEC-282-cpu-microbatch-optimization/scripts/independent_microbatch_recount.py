#!/usr/bin/env python3
"""Independent protected comparison recount; only PASS/FAIL is printed."""
import hashlib
import json
import os
import stat
import statistics
from pathlib import Path

BASE=Path("/root/fdec282-microbatch-20261205")
OLD=Path("/root/fdec280-full-v4-20261205")
FORMATS=("F16","Q8","Q4")
ROLES=("provider_833","provider_1234","base_encoder")
HEADS=("spam","phishing","malware")
STATES=("clear","flagged","unknown")

def protected_directory(p):
    s=p.lstat()
    assert stat.S_ISDIR(s.st_mode) and s.st_uid==0
    assert stat.S_IMODE(s.st_mode)==0o700 and p.resolve(strict=True)==p

def read(p):
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and not stat.S_IMODE(s.st_mode)&0o077
    data=p.read_bytes()
    return json.loads(data),hashlib.sha256(data).hexdigest()

def verified_root(root,count):
    protected_directory(root); protected_directory(root/"cases")
    before,_=read(root/"verification-before-final.json")
    after,_=read(root/"verification-after.json")
    assert before["stage"]=="before" and after["stage"]=="after"
    assert before["phase"]==after["phase"]=="complete"
    for key in ("corpus_sha256","runtime_sha256","wrapper_raw_sha256","wrapper_normalized_sha256","manifest_sha256"):
        assert before[key]==after[key]
    corpus,digest=read(root/"corpus.json")
    assert digest==before["corpus_sha256"]
    assert corpus["source"]=="newly_invented" and corpus["schema"]=="fdec-artificial-safety-smoke/v1"
    rows=corpus["rows"]
    assert len(rows)==count and [r["index"] for r in rows]==list(range(count))
    if count==24:
        assert all(sum(row["group"]==g for row in rows)==8 for g in ("phishing","spam","ordinary"))
    else:
        assert rows[0]["group"]=="ordinary"
    matrix,digest=read(root/"matrix-summary.json")
    assert digest==after["matrix_sha256"]
    assert matrix["phase"]=="complete" and matrix["real_mail"] is False and matrix["test_authority"] is True
    assert [r["format"] for r in matrix["cases"]]==list(FORMATS)
    cases={}
    for fmt,control in zip(FORMATS,matrix["cases"]):
        case,digest=read(root/"cases"/(fmt+".json"))
        assert digest==after["case_sha256"][fmt]
        assert case["format"]==fmt and case["phase"]=="complete"
        assert case["real_mail"] is False and case["test_authority"] is True and case["profile"]==list(ROLES)
        assert case["corpus_sha256"]==before["corpus_sha256"]
        assert not case.get("close_failed") and not case.get("cgroup_metrics_unavailable")
        assert all(case["memory_events"].get(k)==0 for k in ("oom","oom_kill","max"))
        assert type(case["cgroup_peak_bytes"]) is int and case["cgroup_peak_bytes"]>0
        observations=case["observations"]
        assert len(observations)==count
        for i,obs in enumerate(observations):
            assert obs["index"]==i and obs["group"]==rows[i]["group"] and obs["outcome"]=="schema_valid"
            assert isinstance(obs["result"],dict)
            assert type(obs["seconds"]) in (int,float) and 0<=obs["seconds"]<=3600
            assert set(obs["result"]["security"])==set(HEADS)
            assert all(obs["result"]["security"][h] in STATES for h in HEADS)
        assert control["format"]==fmt and control["phase"]=="complete" and control["unit_exit"]==0
        assert control["observations"]==control["schema_valid"]==count and control["errors"]==0
        assert control["memory_metrics_ok"] is True and control["memory_max_events"]==0
        cases[fmt]=case
    return before,rows,cases

def expected_comparison(left,right):
    assert len(left)==len(right)
    out={"paired":len(left),"whole_result_equal":0,"topic_set_equal":0,
         "status_equal":0,"priority_equal":0,"suggested_action_equal":0,
         "security_transitions":{h:{a+" -> "+b:0 for a in STATES for b in STATES} for h in HEADS}}
    for x,y in zip(left,right):
        a,b=x["result"],y["result"]
        out["whole_result_equal"]+=int(a==b)
        out["topic_set_equal"]+=int(set(a["topics"])==set(b["topics"]))
        for key in ("status","priority","suggested_action"):
            out[key+"_equal"]+=int(a[key]==b[key])
        for h in HEADS:
            out["security_transitions"][h][a["security"][h]+" -> "+b["security"][h]]+=1
    return out

def expected_metrics(case):
    return {"cgroup_peak_bytes":case["cgroup_peak_bytes"],
            "process_peak_rss_bytes":case.get("process_peak_rss_bytes"),
            "candidate_seconds":case.get("candidate_seconds"),
            "startup_seconds":case.get("startup_seconds"),
            "median_request_seconds":round(statistics.median(x["seconds"] for x in case["observations"]),3)}

def verify():
    assert os.geteuid()==0
    for p in (Path("/root"),BASE,OLD): protected_directory(p)
    progress,_=read(BASE/"comparison-progress.json")
    assert progress["phase"]=="complete" and progress["real_mail"] is False
    assert [(x["mode"],x["phase"]) for x in progress["modes"]]==[(m,"complete") for m in ("long-baseline","long-small","short-small")]
    before_build,_=read(BASE/"build-before.json"); after_build,_=read(BASE/"build-after.json")
    before_token,_=read(BASE/"token-build-before.json"); after_token,_=read(BASE/"token-build-after.json")
    for a,b in ((before_build,after_build),(before_token,after_token)):
        assert a["stage"]=="before" and b["stage"]=="after" and a["phase"]==b["phase"]=="complete"
        assert {k:v for k,v in a.items() if k!="stage"}=={k:v for k,v in b.items() if k!="stage"}
    old,old_rows,old_cases=verified_root(OLD,24)
    short,short_rows,short_cases=verified_root(BASE/"compare-short-small",24)
    lb,lb_rows,lb_cases=verified_root(BASE/"compare-long-baseline",1)
    ls,ls_rows,ls_cases=verified_root(BASE/"compare-long-small",1)
    assert old["corpus_sha256"]==short["corpus_sha256"] and old_rows==short_rows
    assert lb["corpus_sha256"]==ls["corpus_sha256"] and lb_rows==ls_rows
    assert old["manifest_sha256"]==short["manifest_sha256"]==lb["manifest_sha256"]==ls["manifest_sha256"]
    assert old["runtime_sha256"]==lb["runtime_sha256"]==before_build["baseline_sha256"]
    assert short["runtime_sha256"]==ls["runtime_sha256"]==before_build["small_sha256"]
    token,digest=read(BASE/"token-counts.json")
    assert digest==progress["token_report_sha256"] and token["phase"]=="complete"
    assert token["corpus_sha256"]==lb["corpus_sha256"] and set(token["counts"])==set(FORMATS)
    for fmt in FORMATS:
        values=token["counts"][fmt]
        assert set(values)==set(ROLES)
        for role,n in values.items():
            assert type(n) is int and 512<n<=2048 and (role=="base_encoder" or n+512<=2048)
    report,_=read(BASE/"comparison-aggregate.json")
    assert report["phase"]=="complete" and report["real_mail"] is False
    assert report["long_token_counts"]==token["counts"]
    assert set(report["short"])==set(report["long"])==set(FORMATS)
    for fmt in FORMATS:
        for label,a,b in (("short",old_cases[fmt],short_cases[fmt]),("long",lb_cases[fmt],ls_cases[fmt])):
            result=report[label][fmt]
            assert result["baseline"]==expected_metrics(a)
            assert result["small"]==expected_metrics(b)
            assert result["comparison"]==expected_comparison(a["observations"],b["observations"])

if __name__=="__main__":
    try:
        verify()
    except BaseException:
        print("FAIL: independent microbatch recount")
        raise SystemExit(1)
    print("PASS: independent microbatch recount")
