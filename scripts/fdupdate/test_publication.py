# SPDX-License-Identifier: Apache-2.0
"""Local FDUpdate contract checks. The workflow never invokes this file."""

import contextlib
from email import policy
from email.parser import BytesParser
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from urllib.parse import urlsplit


REVISION = "08eb43300c7052902f57b722586ba7e564009e9f"
PUBLISHER = "docs/examples/github-actions/fdupdate-publish.py"
REPOSITORY = "fedrnv/FDEmailClassifier"
WORKFLOW = f"{REPOSITORY}/.github/workflows/publish.yml@refs/heads/main"
SECRET = "fixture-secret-0123456789"


class MockGateway:
    """Model the bound-target wire contract and persisted receipt after a lost response."""

    def __init__(self, manifest, sha, recipe):
        self.manifest = manifest
        self.target = manifest["publication"]
        self.recipe_sha256 = hashlib.sha256(recipe).hexdigest()
        self.claims = dict(aud="fdupdate-server", repository=REPOSITORY, workflow_ref=WORKFLOW,
                           environment="fdupdate-release", ref="refs/heads/main",
                           event_name="workflow_dispatch", sha=sha)
        self.tokens = {}
        self.journal = {}
        self.posts = []
        self.lose_response = True
        self.corrupt_receipt = False

    def issue(self):
        token = f"synthetic.identity.{len(self.tokens) + 1}"
        self.tokens[token] = self.claims.copy()
        return token

    def connect(self, host, port, *, timeout):
        origin = urlsplit(self.target["origin"])
        assert (host, port, timeout) == (origin.hostname, origin.port or 443, 900)
        return MockConnection(self)

    def receive(self, method, path, headers, body):
        project = self.target["project_key"]
        assert (method, path) == ("POST", f"/v1/publishers/{project}/releases")
        self.posts.append((headers["x-fdupdate-request-id"], headers["Authorization"]))
        expected = dict(aud="fdupdate-server", repository=REPOSITORY, workflow_ref=WORKFLOW,
                        environment="fdupdate-release", ref="refs/heads/main",
                        event_name="workflow_dispatch", sha=headers["x-fdupdate-source-revision"])
        claims = self.tokens.get(headers["Authorization"].removeprefix("Bearer "))
        if (claims != expected or headers["x-fdupdate-project-key"] != project
                or headers["x-fdupdate-publishing-secret"] != SECRET):
            return 401, {}

        assert int(headers["Content-Length"]) == len(body)
        mime_type = headers["Content-Type"].encode("ascii")
        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + mime_type + b"\r\n\r\n" + body)
        parts = list(message.iter_parts())
        assert not message.defects
        assert [p.get_param("name", header="content-disposition") for p in parts] == ["plan", "artifact"]
        assert [p.get_content_type() for p in parts] == ["application/json", "application/octet-stream"]
        plan_bytes = parts[0].get_payload(decode=True)
        plan = json.loads(plan_bytes)
        assert plan["schema"] == "fdupdate/publication-plan/v1"
        assert plan["key_id"] == self.target["key_id"]
        assert len(plan["artifacts"]) == 1
        artifact = plan["artifacts"][0]
        evidence = artifact["evidence"]
        assert evidence["source_revision"] == hashlib.sha256(expected["sha"].encode("ascii")).hexdigest()
        assert evidence["build_recipe_sha256"] == self.recipe_sha256
        scope = {"product_id": "product", "component_id": "component",
                 "platform": "platform", "architecture": "architecture"}
        if any(evidence[field] != self.target[key] for field, key in scope.items()):
            return 403, {}

        sha = self.manifest["sha256"]
        artifact_bytes = parts[1].get_payload(decode=True)
        assert hashlib.sha256(artifact_bytes).hexdigest() == evidence["sha256"] == sha
        assert len(artifact_bytes) == evidence["size"] == self.manifest["bytes"]
        assert parts[1].get_filename() == evidence["artifact_file"] == self.target["artifact"]
        assert evidence["version"] == self.manifest["version"]
        assert artifact["url"] == f"{self.target['origin']}/downloads/{project}/{plan['release_id']}/{sha}"
        request_id = headers["x-fdupdate-request-id"]
        assert request_id == "github-" + plan["release_id"].removeprefix("gh-")
        fingerprint = (headers["x-fdupdate-source-revision"], headers["x-fdupdate-publication-comment"], plan_bytes)
        if request_id in self.journal:
            previous, receipt = self.journal[request_id]
            if fingerprint != previous:
                return 409, {}
        else:
            assert fingerprint[1] == self.target["comment"]
            receipt = dict(release_id=plan["release_id"], sequence=plan["sequence"], artifacts=[sha],
                           payload_sha256=hashlib.sha256(plan_bytes).hexdigest())
            self.journal[request_id] = (fingerprint, receipt)
        if self.lose_response:
            self.lose_response = False
            raise ConnectionResetError("synthetic response lost after commit")
        return 200, dict(receipt, artifacts=[]) if self.corrupt_receipt else receipt


class MockConnection:
    def __init__(self, gateway):
        self.gateway = gateway
        self.headers = {}
        self.body = bytearray()

    def putrequest(self, method, path):
        self.method, self.path = method, path

    def putheader(self, name, value):
        self.headers[name] = value

    def endheaders(self):
        pass

    def send(self, data):
        self.body.extend(data)

    def getresponse(self):
        status, receipt = self.gateway.receive(self.method, self.path, self.headers, self.body)
        response = io.BytesIO(json.dumps(receipt).encode("ascii"))
        response.status = status
        return response

    def close(self):
        pass


def verify_stage(stage, manifest):
    publisher_path = stage / "fdupdate-publish.py"
    spec = importlib.util.spec_from_file_location("pinned_publisher", publisher_path)
    publisher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publisher)

    release = manifest["publication"]
    sha = os.environ["GITHUB_SHA"]
    run = dict(id=735, head_sha=sha, event="workflow_dispatch", head_branch="main",
               repository={"full_name": REPOSITORY}, created_at="2026-12-20T00:00:00Z")
    oidc_url = "https://fixture.actions.githubusercontent.com/token"
    env = dict(GITHUB_WORKSPACE=str(stage), GITHUB_EVENT_NAME="workflow_dispatch",
               GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=REPOSITORY, GITHUB_SHA=sha, GITHUB_RUN_ID="735",
               FDUPDATE_ORIGIN=release["origin"], FDUPDATE_PROJECT_KEY=release["project_key"],
               FDUPDATE_KEY_ID=release["key_id"], FDUPDATE_PUBLICATIONS_FILE="publications.json",
               RELEASE_VERSION=manifest["version"], PUBLICATION_COMMENT=release["comment"],
               FDUPDATE_PUBLISHING_SECRET=SECRET, GH_TOKEN="fixture-github-read",
               ACTIONS_ID_TOKEN_REQUEST_URL=oidc_url, ACTIONS_ID_TOKEN_REQUEST_TOKEN="fixture-oidc-request")
    gateway = MockGateway(manifest, sha, (stage / ".github/workflows/fdupdate-release.yml").read_bytes())

    def identity(url, token):
        if url == f"https://api.github.com/repos/{REPOSITORY}/actions/runs/735":
            assert token == env["GH_TOKEN"]
            return run.copy()
        assert url == oidc_url + "?audience=fdupdate-server"
        assert token == env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]
        return {"value": gateway.issue()}

    def invoke(exception=None, message=None, **changes):
        with patch.dict(os.environ, dict(env, **changes), clear=True):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                try:
                    publisher.main()
                except (ValueError, ConnectionResetError) as error:
                    if exception is None:
                        raise
                    assert isinstance(error, exception) and message in str(error)
                else:
                    assert exception is None
                    assert "publication accepted" in output.getvalue()
            assert SECRET not in output.getvalue()

    with patch.object(publisher, "json_get", side_effect=identity), \
            patch.object(publisher.http.client, "HTTPSConnection", side_effect=gateway.connect), \
            patch("socket.socket", side_effect=AssertionError("real socket forbidden")):
        invoke(ValueError, "publishing secret", FDUPDATE_PUBLISHING_SECRET="")
        invoke(ValueError, "Invalid SemVer", RELEASE_VERSION="01.2.3")
        assert not gateway.tokens and not gateway.posts and not gateway.journal
        for field in ("aud", "repository", "workflow_ref", "environment", "ref", "event_name", "sha"):
            with patch.dict(gateway.claims, {field: "wrong"}):
                invoke(ValueError, "HTTP 401")
        invoke(ValueError, "HTTP 401", FDUPDATE_PUBLISHING_SECRET="different-fixture-secret")
        with patch.dict(release, {"component": "outside-registered-scope"}):
            invoke(ValueError, "HTTP 403")
        assert not gateway.journal

        invoke(ConnectionResetError, "response lost")
        first_request, first_token = gateway.posts[-1]
        accepted = gateway.journal.copy()
        assert len(accepted) == 1
        invoke()
        retry_request, retry_token = gateway.posts[-1]
        assert retry_request == first_request and retry_token != first_token and gateway.journal == accepted
        invoke(ValueError, "HTTP 409", PUBLICATION_COMMENT="Changed after approval.")
        gateway.corrupt_receipt = True
        invoke(ValueError, "receipt does not match")
        assert gateway.journal == accepted
    print(f"PASS: {manifest['target']} scoped upload, lost-response retry, conflict and receipt checks.")


def run_harness(upstream, scratch, verifier):
    """Materialize the pinned blob in an owned temporary directory under local."""
    doc_dir = Path(__file__).resolve().parents[2] / "docs" / "release" / "fdupdate"
    with tempfile.TemporaryDirectory(prefix="f52-", dir=scratch) as root:
        publisher = Path(root) / "fdupdate-publish.py"
        publisher.write_bytes(subprocess.check_output(["git", "-C", upstream, "show", f"{REVISION}:{PUBLISHER}"]))
        shell = "powershell" if os.name == "nt" else "pwsh"
        subprocess.run([shell, "-NoProfile", "-File", str(doc_dir / "Test-StageRelease.ps1"),
                        "-CanonicalPublisher", str(publisher), "-Verifier", str(Path(verifier).resolve()),
                        "-Python", sys.executable],
                       env=dict(os.environ, TMP=root, TEMP=root, TMPDIR=root), check=True)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--upstream":
        run_harness(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 3:
        verify_stage(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()))
    else:
        sys.exit("Usage: python -B scripts/fdupdate/test_publication.py --upstream <FDUpdate checkout> <ignored scratch directory> <compiled FDEC-051 verifier>")
