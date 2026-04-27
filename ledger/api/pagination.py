"""Cursor pagination for UUIDv7-keyed resources.

A cursor is a URL-safe base64 encoding of `{"id": "<uuidv7>"}`. UUIDv7's
time-ordering means the id alone is a sufficient sort key; we don't need to
include `created_at`. Validation rejects v4 / v1 UUIDs and any non-conforming
payload, so a malformed cursor cannot silently produce a wrong page.
"""

from __future__ import annotations

import base64
import binascii
import json
from uuid import UUID

from rest_framework.pagination import BasePagination
from rest_framework.response import Response

from ledger.domain.errors import InvalidCursorError, InvalidLimitError

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def encode_cursor(last_id: UUID) -> str:
    payload = json.dumps({"id": str(last_id)}).encode()
    return base64.urlsafe_b64encode(payload).rstrip(b"=").decode()


def decode_cursor(cursor: str) -> UUID:
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode())
    except (binascii.Error, ValueError) as exc:
        raise InvalidCursorError("Cursor is not valid base64.") from exc
    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InvalidCursorError("Cursor is not valid JSON.") from exc
    if not isinstance(payload, dict) or "id" not in payload:
        raise InvalidCursorError("Cursor payload missing 'id'.")
    try:
        parsed = UUID(payload["id"])
    except (ValueError, TypeError) as exc:
        raise InvalidCursorError("Cursor 'id' is not a valid UUID.") from exc
    if parsed.version != 7:
        raise InvalidCursorError("Cursor 'id' must be a UUIDv7.")
    return parsed


def parse_limit(raw: str | None) -> int:
    if raw is None:
        return DEFAULT_LIMIT
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise InvalidLimitError(f"Limit {raw!r} is not an integer.") from exc
    if value < 1 or value > MAX_LIMIT:
        raise InvalidLimitError(f"Limit must be in 1..{MAX_LIMIT}, got {value}.")
    return value


class UuidV7CursorPagination(BasePagination):
    """DRF pagination shim. Used as the default pagination class so DRF's
    OpenAPI schema generator describes the cursor parameters correctly. The
    actual pagination lookup is done by views directly via parse_limit /
    decode_cursor / encode_cursor — this class is just metadata.
    """

    def paginate_queryset(self, queryset, request, view=None):  # pragma: no cover — unused at runtime
        raise NotImplementedError("pagination is handled manually in views")

    def get_paginated_response(self, data):  # pragma: no cover
        return Response({"items": data, "next_cursor": None})
