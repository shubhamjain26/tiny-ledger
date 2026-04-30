from __future__ import annotations

import base64
import binascii
import json
from uuid import UUID

from ledger_fastapi.errors import InvalidCursorError, InvalidLimitError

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
