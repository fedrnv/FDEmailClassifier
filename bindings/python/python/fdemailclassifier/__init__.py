"""Local, versioned FDEmailClassifier bindings; no network or mailbox actions."""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Literal, Optional, TypedDict, cast

from . import _native

ModelUnavailableError = _native.ModelUnavailableError
InvalidInputError = _native.InvalidInputError
ClassificationError = _native.ClassificationError
BusyError = _native.BusyError
CancelledError = _native.CancelledError
StatusAuthenticationError = _native.StatusAuthenticationError
StatusObservationError = _native.StatusObservationError
StatusObserver = _native.StatusObserver
PreliminaryCandidate = _native.PreliminaryCandidate
PreliminaryNativeBundle = _native.PreliminaryNativeBundle
PreliminaryUseObservation = _native.PreliminaryUseObservation
BoundRequest = _native.BoundRequest
PendingBoundResult = _native.PendingBoundResult
BoundResult = _native.BoundResult
prepare_candidate = _native.prepare_candidate

Topic = Literal["work", "personal", "finance", "shopping", "travel", "social", "newsletters", "marketing", "education", "health", "legal", "other"]
Status = Literal["classified", "unknown", "abstained"]
Priority = Literal["unknown", "low", "normal", "high", "urgent"]
Assessment = Literal["unknown", "clear", "flagged"]
Action = Literal["none", "review", "reply", "archive"]
ModelRole = Literal["provider_833", "provider_1234", "base_encoder"]

class SignedUseInputs(TypedDict):
    issuer_public_key: bytes
    grant: bytes
    grant_signature: bytes
    status: bytes
    status_signature: bytes
    manifest_sha256: str
    description_sha256: str
    installation_sha256: str
    status_sha256: str
    minimum_status_revision: int
    now_utc_seconds: int
    maximum_status_age_seconds: int
    maximum_grant_lifetime_seconds: int

class Security(TypedDict):
    spam: Assessment
    phishing: Assessment
    malware: Assessment

class Classification(TypedDict):
    schema_version: Literal["1"]
    status: Status
    topics: list[Topic]
    priority: Priority
    security: Security
    suggested_action: Action

@dataclass(frozen=True, repr=False)
class PreparedEmail:
    """Private text; do not log or include in diagnostics."""
    subject: str
    body: str
    subject_truncated: bool
    body_truncated: bool


def prepare_fields(subject: str, body: str, *, html: bool = False) -> PreparedEmail:
    return PreparedEmail(*_native.prepare_fields(subject, body, html))


def prepare_mime(raw: bytes) -> PreparedEmail:
    return PreparedEmail(*_native.prepare_mime(raw))


def parse_result(raw: str) -> Classification:
    """Decode the strict version-1 contract; invalid data never enters the result."""
    return cast(Classification, json.loads(_native.validate_result(raw)))


class ClassificationRequest:
    """One submitted request. Result may be consumed once; cancel is idempotent."""

    def __init__(self, handle: _native.NativeRequest) -> None:
        self._handle = handle

    def result(self) -> Classification:
        """Wait for the result, raising CancelledError when this request is cancelled."""
        return parse_result(self._handle.result())

    def cancel(self) -> None:
        """Signal this request only; a result already returned cannot be retracted."""
        self._handle.cancel()


class Classifier:
    """A local selected-model session; the host owns trust and rights checks."""
    _handle: Optional[_native.NativeClassifier]

    def __init__(self) -> None:
        self._handle = _native.open_classifier()

    @classmethod
    def from_host_bundle(
        cls, bundle: PreliminaryNativeBundle, signed: SignedUseInputs, *,
        context_tokens: Optional[int] = None, threads: Optional[int] = None,
        queue_capacity: Optional[int] = None, request_timeout_seconds: Optional[int] = None,
        startup_timeout_seconds: Optional[int] = None,
        model_roles: Optional[tuple[ModelRole, ...]] = None,
    ) -> Classifier:
        """Consume a bundle under the caller's independently managed host authority."""
        handle = bundle.start_host_controlled(
            signed, context_tokens=context_tokens, threads=threads, queue_capacity=queue_capacity,
            request_timeout_seconds=request_timeout_seconds, startup_timeout_seconds=startup_timeout_seconds,
            model_roles=model_roles,
        )
        instance = cls.__new__(cls)
        instance._handle = handle
        return instance

    def classify(self, subject: str, body: str, *, html: bool = False, attempts: int = 1) -> Classification:
        handle = self._handle
        if handle is None:
            raise ClassificationError("classifier is closed")
        return parse_result(handle.classify(subject, body, html=html, attempts=attempts))

    def submit(self, subject: str, body: str, *, html: bool = False, attempts: int = 1) -> ClassificationRequest:
        """Submit one request whose result can be cancelled from another thread."""
        handle = self._handle
        if handle is None:
            raise ClassificationError("classifier is closed")
        return ClassificationRequest(handle.submit(subject, body, html=html, attempts=attempts))

    def submit_bound(self, subject: str, body: str, *, html: bool = False, attempts: int = 1) -> BoundRequest:
        """Submit for opaque result binding; admission and publication remain external."""
        handle = self._handle
        if handle is None:
            raise ClassificationError("classifier is closed")
        return handle.submit_bound(subject, body, html=html, attempts=attempts)

    def close(self) -> None:
        """Stop the entire session; this can cancel all its in-flight work."""
        handle = self._handle
        self._handle = None
        if handle is not None:
            handle.close()

    def __enter__(self) -> Classifier:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


__all__ = ["BoundRequest", "BoundResult", "PendingBoundResult", "BusyError", "CancelledError", "Action", "Assessment", "Classification", "ClassificationError", "ClassificationRequest", "Classifier", "InvalidInputError", "ModelRole", "ModelUnavailableError", "PreliminaryCandidate", "PreliminaryNativeBundle", "PreliminaryUseObservation", "PreparedEmail", "Priority", "Security", "SignedUseInputs", "Status", "StatusAuthenticationError", "StatusObservationError", "StatusObserver", "Topic", "parse_result", "prepare_candidate", "prepare_fields", "prepare_mime"]
