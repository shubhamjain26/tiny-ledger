"""Translate exceptions to RFC 7807 Problem Details.

Maps the domain error hierarchy (ledger.domain.errors) to consistent
`application/problem+json` responses. DRF's ValidationError gets translated to
400 INVALID_REQUEST_BODY with a field-keyed `errors` extension. Anything
unrecognized becomes a generic 500 INTERNAL_ERROR with no internals leaked.
"""

from __future__ import annotations

from typing import Any

from django.http import Http404
from rest_framework import exceptions as drf_exc
from rest_framework.response import Response

from ledger.domain.errors import AccountNotFoundError, DomainError

_TYPE_BASE = "https://tinyledger.example/errors/"


def _problem(
    *,
    status: int,
    code: str,
    title: str,
    detail: str,
    instance: str,
    extras: dict[str, Any] | None = None,
) -> Response:
    body: dict[str, Any] = {
        "type": _TYPE_BASE + code.lower().replace("_", "-"),
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance,
        "code": code,
    }
    if extras:
        body.update(extras)
    response = Response(body, status=status, content_type="application/problem+json")
    # DRF applies the content_type= argument only at render time, which is too late
    # for unit tests that inspect response["Content-Type"] before the response is
    # rendered. The explicit header assignment ensures the header is present
    # immediately, making both production and test behaviour consistent.
    response["Content-Type"] = "application/problem+json"
    return response


def problem_details_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    request = context.get("request")
    instance = request.path if request is not None else ""

    if isinstance(exc, DomainError):
        return _problem(
            status=exc.http_status,
            code=exc.code,
            title=type(exc).__name__,
            detail=str(exc) or type(exc).__name__,
            instance=instance,
        )

    if isinstance(exc, Http404):
        return _problem(
            status=404, code=AccountNotFoundError.code,
            title="Not Found", detail="Resource not found.", instance=instance,
        )

    if isinstance(exc, drf_exc.MethodNotAllowed):
        return _problem(
            status=405, code="METHOD_NOT_ALLOWED",
            title="Method Not Allowed", detail=str(exc.detail), instance=instance,
        )

    if isinstance(exc, drf_exc.UnsupportedMediaType):
        return _problem(
            status=415, code="UNSUPPORTED_MEDIA_TYPE",
            title="Unsupported Media Type", detail=str(exc.detail), instance=instance,
        )

    if isinstance(exc, drf_exc.ParseError):
        return _problem(
            status=400, code="INVALID_REQUEST_BODY",
            title="Invalid Request Body", detail=str(exc.detail), instance=instance,
        )

    if isinstance(exc, drf_exc.ValidationError):
        # Field-keyed details surface as the `errors` extension member.
        return _problem(
            status=400, code="INVALID_REQUEST_BODY",
            title="Invalid Request Body",
            detail="One or more fields failed validation.",
            instance=instance,
            extras={"errors": exc.detail},
        )

    if isinstance(exc, drf_exc.APIException):
        # Catch-all for any other DRF-raised exception (Throttled, NotAuthenticated,
        # PermissionDenied, etc.) — translate to a Problem Details response with
        # the DRF status code rather than letting it 500.
        return _problem(
            status=getattr(exc, "status_code", 500),
            code="INTERNAL_ERROR",
            title=type(exc).__name__,
            detail=str(getattr(exc, "detail", "")) or "An error occurred.",
            instance=instance,
        )

    # Unknown error — leak nothing.
    return _problem(
        status=500, code="INTERNAL_ERROR",
        title="Internal Server Error",
        detail="An unexpected error occurred.",
        instance=instance,
    )
