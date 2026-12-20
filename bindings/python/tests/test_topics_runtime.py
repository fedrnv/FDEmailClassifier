"""Installed, native CPU topics checks using only synthetic email, keys, and weights."""
import json
import os
from pathlib import Path
import struct
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest

import fdemailclassifier as fdec
from test_candidate import encoded, hexdigest


SUBJECT = "Synthetic subject"
BODY = "Synthetic body"
GRANT_ID = "a" * 64
INSTALLATION = "d" * 64
KEY = Ed25519PrivateKey.from_private_bytes(bytes([7]) * 32)
TOPIC_PURPOSE = "fdfiles-private-topic-classification/v1"
UNKNOWN_SECURITY = dict(spam="unknown", phishing="unknown", malware="unknown")
SYNTHETIC_ANSWER = dict(schema_version="1", status="classified", topics=["work", "finance"],
                        priority="urgent", security=dict(spam="clear", phishing="flagged", malware="clear"),
                        suggested_action="archive")


def technical_model(source, answer):
    """Make deterministic greedy output using the pinned synthetic GGUF's layout.

    No trained weights are used. Zero the single transformer's residual
    branches and give ordinary and answer tokens orthogonal embeddings.
    An untied output matrix then emits the answer token followed by EOS.
    For abstention the first next token is EOS instead.
    """
    assert hexdigest(source) == "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    old_header_end = 5933701
    old_weights = 5933728
    vocab_size, width = 151936, 32
    answer_id, eos_id = 150000, 151645
    row_size = width * 2
    table = source[:old_header_end]
    token_key = b"tokenizer.ggml.tokens"
    offset = table.index(token_key) + len(token_key)
    assert struct.unpack_from("<IIQ", table, offset) == (9, 8, vocab_size)
    offset += struct.calcsize("<IIQ")
    for _ in range(answer_id):
        offset += 8 + struct.unpack_from("<Q", table, offset)[0]
    old_size = struct.unpack_from("<Q", table, offset)[0]
    piece = encoded(answer or SYNTHETIC_ANSWER)
    table = (table[:offset] + struct.pack("<Q", len(piece)) + piece
             + table[offset + 8 + old_size:])

    output_offset = len(source) - old_weights
    # GGUF f16 tensor with shape [embedding width, vocabulary].
    name = b"output.weight"
    table += struct.pack("<Q", len(name)) + name + struct.pack(
        "<IQQIQ", 2, width, vocab_size, 1, output_offset)
    tensor_count, = struct.unpack_from("<Q", table, 8)
    table = table[:8] + struct.pack("<Q", tensor_count + 1) + table[16:]
    table += bytes(-len(table) % 32)

    one = struct.pack("<e", 1.0)
    weights = bytearray(output_offset + vocab_size * row_size)
    embedding = one + bytes(row_size - 2)
    weights[:vocab_size * row_size] = embedding * vocab_size
    weights[answer_id * row_size:answer_id * row_size + 4] = bytes(2) + one
    norm_offset = output_offset - width * 4
    weights[norm_offset:output_offset] = struct.pack("<f", 1.0) * width
    first_id = answer_id if answer else eos_id
    struct.pack_into("<e", weights, output_offset + first_id * row_size, 1.0)
    struct.pack_into("<e", weights, output_offset + eos_id * row_size + 2, 1.0)
    return table + weights


def sign_status(signed, *, revision=5, revoked=()):
    status = encoded(dict(schema="fdec-private-use-status/v1", installation_sha256=INSTALLATION,
                          revision=revision, issued_at=120, expires_at=180, revoked_grants=list(revoked)))
    return dict(signed, status=status, status_sha256=hexdigest(status),
                status_signature=KEY.sign(b"fdec-private-use-status/v1\0" + status))


def sign_grant(signed, **changes):
    grant = encoded(dict(json.loads(signed["grant"]), **changes))
    return dict(signed, grant=grant, grant_signature=KEY.sign(b"fdec-private-use-grant/v2\0" + grant))


@pytest.fixture(scope="module")
def technical_source():
    if not hasattr(fdec._native, "_synthetic_self_test"):
        pytest.skip("model fixture identities require the synthetic-fixtures wheel")
    path = os.environ.get("FDEC_TEST_GGUF")
    if not path:
        pytest.skip("fixed synthetic GGUF unavailable")
    return Path(path).read_bytes()


def package(root, technical_source, answer):
    cache = root / "cache"
    cache.mkdir()
    staging = root / "stage"
    staging.mkdir()
    prompt = encoded({
        "schema": "fdec-mlx-classifier-inference/v1",
        "training_prompt_sha256": "a" * 64,
        "system": "Synthetic system.",
        "message_encoding": "system-then-user-canonical-subject-body-json/v1",
        "chat_template_options": dict(tokenize=True, return_dict=False, add_generation_prompt=True,
                                      enable_thinking=False),
        "model_id": "Qwen/Qwen3-0.6B", "model_revision": "c1899de289a04d12100db370d81485cdf75e47ca",
        "max_prompt_tokens": 2048, "max_new_tokens": 512,
        "decoding": "greedy-stop-strict-classification-json/v1",
    })

    def payload(path, extension, data):
        digest = hexdigest(data)
        (cache / f"{digest}.{extension}").write_bytes(data)
        return dict(path=path, sha256=digest, size=len(data))

    model = payload("providers/833_step650/classifier-f16.gguf", "gguf",
                    technical_model(technical_source, answer))
    runtime_prompt = payload("runtime-contract.json", "json", prompt)
    manifest = encoded(dict(schema="fdec-topics-only-package/v1", provider="833_step650", language="und",
                            model=model, evaluated_prompt=runtime_prompt,
                            prompt_canonical_sha256=runtime_prompt["sha256"]))
    grant = encoded(dict(schema="fdec-private-use-grant/v2", grant_id=GRANT_ID,
                         manifest_sha256=hexdigest(manifest), description_sha256=hexdigest(prompt),
                         installation_sha256=INSTALLATION, purpose=TOPIC_PURPOSE,
                         evidence_sha256="e" * 64, not_before=100, not_after=200, languages=["und"]))
    signed = sign_grant(sign_status(dict(issuer_public_key=KEY.public_key().public_bytes_raw(),
                             grant=grant, manifest_sha256=hexdigest(manifest), description_sha256=hexdigest(prompt),
                             installation_sha256=INSTALLATION, minimum_status_revision=5,
                             now_utc_seconds=150, maximum_status_age_seconds=60,
                             maximum_grant_lifetime_seconds=100)))
    return cache, staging, manifest, signed


def prepare(cache, manifest, signed):
    return fdec.prepare_topics_candidate(str(cache), 32 * 1024**2, 96 * 1024**2, manifest, signed)


def start(candidate, staging, signed, **kwargs):
    if os.name == "nt":
        kwargs["staging_dir"] = str(staging)
    return candidate.start_host_controlled(signed, **kwargs)


def bind(request, candidate, signed):
    return request.wait().bind(SUBJECT, BODY, candidate, signed, request=request)


@pytest.mark.parametrize("answer", [SYNTHETIC_ANSWER, {}], ids=["two-topics", "abstain"])
def test_topics_or_abstention(tmp_path, technical_source, answer):
    cache, staging, manifest, signed = package(tmp_path, technical_source, answer)
    candidate = prepare(cache, manifest, signed)
    # No paths for the second provider, encoder, heads or calibrations exist.
    assert sorted(p.suffix for p in cache.iterdir()) == [".gguf", ".json"]
    model_file, = cache.glob("*.gguf")
    model_file.write_bytes(b"GGUF replacement")
    session = start(candidate, staging, signed)
    try:
        request = session.submit_bound(SUBJECT, BODY, signed)
        result = bind(request, candidate, signed)
        assert fdec.parse_result(result.classification_json(signed)) == dict(
            schema_version="1", status="classified" if answer else "abstained",
            topics=answer.get("topics", []), priority="unknown", security=UNKNOWN_SECURITY,
            suggested_action="review")
    finally:
        session.close()


def test_binding_and_controls(tmp_path, technical_source):
    cache, staging, manifest, signed = package(tmp_path, technical_source, SYNTHETIC_ANSWER)
    alternate_root = tmp_path / "alternate"
    alternate_root.mkdir()
    other_cache, other_stage, other_manifest, other_signed = package(
        alternate_root, technical_source, dict(SYNTHETIC_ANSWER, topics=["other"]))
    alternate = prepare(other_cache, other_manifest, other_signed)
    with pytest.raises(fdec.ModelUnavailableError):
        start(alternate, other_stage, other_signed)
    del alternate

    full_scope = sign_grant(signed, purpose="fdfiles-private-classification/v1")
    with pytest.raises(fdec.ModelUnavailableError):
        prepare(cache, manifest, full_scope)
    candidate = prepare(cache, manifest, signed)
    revoked = sign_status(signed, revision=6, revoked=(GRANT_ID,))
    changed = sign_status(dict(signed, now_utc_seconds=151), revision=6)
    with pytest.raises(fdec.ModelUnavailableError):
        start(candidate, staging, revoked)
    session = start(candidate, staging, signed, queue_capacity=2)
    try:
        def submit():
            return session.submit_bound(SUBJECT, BODY, signed)

        request, same_input = submit(), submit()
        pending = request.wait()
        with pytest.raises(fdec.InvalidInputError):
            pending.bind(SUBJECT, BODY, candidate, signed, request=same_input)
        with pytest.raises(fdec.ClassificationError):
            pending.bind(SUBJECT, BODY, candidate, signed, request=request)
        assert bind(same_input, candidate, signed)

        for subject, body, html in ((SUBJECT + " ", BODY, False), (SUBJECT, BODY + " ", False),
                                    (SUBJECT, BODY, True)):
            request = submit()
            with pytest.raises(fdec.InvalidInputError):
                request.wait().bind(subject, body, candidate, signed, request=request, html=html)
        for substituted in (
            dict(signed, manifest_sha256="f" * 64),
            sign_grant(signed, grant_id="b" * 64),
            dict(signed, now_utc_seconds=181),
        ):
            with pytest.raises(fdec.ModelUnavailableError):
                bind(submit(), candidate, substituted)

        request = submit()
        request.cancel()
        with pytest.raises(fdec.CancelledError):
            request.wait()
        request = submit()
        pending = request.wait()
        request.cancel()
        with pytest.raises(fdec.CancelledError):
            pending.bind(SUBJECT, BODY, candidate, signed, request=request)

        request = submit()
        result = bind(request, candidate, signed)
        with pytest.raises(fdec.ModelUnavailableError):
            result.classification_json(dict(signed, now_utc_seconds=181))
        assert result.classification_json(dict(signed, now_utc_seconds=151))
        with pytest.raises(fdec.ModelUnavailableError):
            result.classification_json(signed)
        request.cancel()
        with pytest.raises(fdec.CancelledError):
            result.classification_json(dict(signed, now_utc_seconds=151))

        current = dict(signed, now_utc_seconds=151)
        request = session.submit_bound(SUBJECT, BODY, current)
        result = bind(request, candidate, current)
        with pytest.raises(fdec.ModelUnavailableError):
            session.submit_bound(SUBJECT, BODY, changed)
        with pytest.raises(fdec.ModelUnavailableError):
            result.classification_json(current)
    finally:
        session.close()

    timeout_session = start(candidate, staging, changed, request_timeout_seconds=1)
    try:
        request = timeout_session.submit_bound(SUBJECT, BODY, changed)
        time.sleep(1.05)
        with pytest.raises(TimeoutError):
            request.wait()
    finally:
        timeout_session.close()
