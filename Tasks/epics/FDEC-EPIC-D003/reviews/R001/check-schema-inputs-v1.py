import hashlib,json,pathlib,subprocess,sys,urllib.request
root=pathlib.Path("training/data/export-sbom-schema-v2")
rows=json.loads(pathlib.Path("Tasks/items/ai/FDEC-019-model-export-and-provenance/evidence/sbom-schema-observations-v2.json").read_text())["files"]
root.mkdir(parents=True,exist_ok=False)
written=[]
try:
    for row in rows:
        with urllib.request.urlopen(row["url"],timeout=20) as response:
            value=response.read(row["size"]+1)
        assert len(value)==row["size"] and hashlib.sha256(value).hexdigest()==row["sha256"]
        path=root/row["filename"]
        path.write_bytes(value)
        written.append(path)
    subprocess.run([sys.executable,"-B","training/export/verify-schema-inputs.py"],check=True)
finally:
    for path in written:
        path.unlink()
    root.rmdir()
