import hashlib, importlib.util, io, json, os, re, subprocess
from contextlib import redirect_stdout
def git(*args):
    return subprocess.check_output(["git",*args])
def oid(*args):
    return git(*args).decode().strip()
ledger="1c4687c1a9a85a8bcb6b6808b3598c3e2117322a"
gate="Tasks/items/quality/FDEC-020-targeted-integration-gate"
candidate=oid("rev-parse","HEAD")
assert candidate=="ce0940e4b8cbe06cf34eeb84570df754cc6d4ff1"
proof=json.loads(git("show",f"{ledger}:{gate}/evidence/development-gate-closure-proof-v1.json"))
assert proof["source_sha"]==candidate
assert proof["source_tree"]==oid("rev-parse","HEAD^{tree}")
assert [r["result"] for r in proof["results"]]==["PASS","PASS"]
ready=json.loads(git("show",f"{ledger}:{gate}/evidence/development-gate-close-readiness-v1.json"))
references={}
def collect(v):
    if isinstance(v,dict):
        if set(("path","sha256")) <= v.keys():
            assert references.setdefault(v["path"],v["sha256"])==v["sha256"]
        for nested in v.values():
            collect(nested)
    if isinstance(v,list):
        for nested in v:
            collect(nested)
for obj in (proof,ready):
    collect(obj)
with subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as blobs:
    for path, digest in references.items():
        blobs.stdin.write(f"{ledger}:{path}\n".encode())
        blobs.stdin.flush()
        header=blobs.stdout.readline().split()
        assert len(header)==3 and header[1]==b"blob",path
        payload=blobs.stdout.read(int(header[2]))
        assert blobs.stdout.read(1)==b"\n"
        assert hashlib.sha256(payload).hexdigest()==digest,path
    blobs.stdin.close()
    assert blobs.wait()==0
diff=oid("diff","--name-status",candidate,ledger).splitlines()
assert len(diff)==6
assert all(line.startswith("A\t"+gate+"/") or line=="A\tTasks/version-requests/FDEC-020.json" for line in diff)
assert hashlib.sha256(git("show","HEAD:Tasks/tasks_file_structure_v5_13.md")).hexdigest()==proof["policy_sha256"]
print("Canonical ledger:",len(references),"SHA-256 bindings; six allowed additions; exact source/tree/policy.")
spec=importlib.util.spec_from_file_location("d003","scripts/verification/d003.py")
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
plan=[]
def capture(label, command, env, timeout):
    plan.append((label,command,env,timeout))
    return label!="export containers and rights"
runner.run=capture
runner.os.environ["FDEC_REVIEW_SENTINEL"]="synthetic"
runner.sys.argv=["d003","--export-python",runner.sys.executable]
out=io.StringIO()
with redirect_stdout(out):
    result=runner.main()
assert result==1 and out.getvalue().strip()=="D003 local gate groups: 9/10 passed"
assert [label for label,*_ in plan]==["direct Python interactions","stock baseline","CPU trainer and checkpoint","multilabel evaluation","calibration and source admission","Rust calibration consumer","MLX protected numerical handoff","export containers and rights","export SBOM schema input identity","Q5 synthetic budget controls"]
for label,cmd,env,timeout in plan:
    assert "FDEC_REVIEW_SENTINEL" not in env and env["HF_HUB_OFFLINE"]=="1" and env["CUDA_VISIBLE_DEVICES"]==""
    assert 0<timeout<=900
    if cmd[0]=="cargo":
        assert "--offline" in cmd and "--locked" in cmd
print("Gate driver: all 10 mapped groups and local controls; injected export failure exits 1.")
