"""Idempotency key helpers for POST /deposits and POST /withdrawals.

Protocol:
- Client sends Idempotency-Key: <opaque string, 1–255 chars> on every mutation.
- First call: execute, store (key, request_hash, response) inside the
  same transaction.atomic() as the service call, then return the live response.
- Replay (same key + same account + same amount): return stored response, no re-execution.
- Conflict (same key, different account or amount): raise IdempotencyConflictError (409).

On PostgreSQL a race between two concurrent first-writes with the same key can slip
through the pre-check; the UNIQUE constraint on `key` ensures only one INSERT succeeds.
The loser should catch IntegrityError, re-fetch, and return the stored response — not
implemented here (out of scope for this take-home).
"""

from __future__ import annotations

import hashlib
import json
from uuid import UUID

from rest_framework.response import Response

from ledger.domain.errors import (
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
    MissingIdempotencyKeyError,
)
from ledger.infrastructure.models import IdempotencyRecord


def validate_key(key: str | None) -> str:
    """Return the key if valid; raise a domain error otherwise.

    None (header absent) → MissingIdempotencyKeyError
    "" or len > 255 (header present but unusable) → InvalidIdempotencyKeyError
    """
    if key is None:
        raise MissingIdempotencyKeyError("Idempotency-Key header is required on this endpoint.")
    if len(key) == 0 or len(key) > 255:
        raise InvalidIdempotencyKeyError(
            "Idempotency-Key must be between 1 and 255 characters."
        )
    return key


def build_request_hash(account_id: UUID, amount: str) -> str:
    """SHA-256 fingerprint of the mutation's financial parameters.

    Only account_id and amount are hashed — description is intentionally
    excluded because it is advisory metadata that does not affect the
    double-entry ledger outcome. A replay with the same key and amount but
    a different description is treated as an identical request and returns
    the stored response without re-executing.
    """
    return hashlib.sha256(f"{account_id}:{amount}".encode()).hexdigest()


def lookup_record(key: str, request_hash: str) -> Response | None:
    """Return a stored Response if this key was used before, None if it is new.

    Raises IdempotencyConflictError if the key was used with a different request
    (different account or amount) — this indicates a client programming error.
    The conflict is detected via request_hash = SHA-256(account_id:amount);
    account_id is not stored as a separate column.
    """
    try:
        record = IdempotencyRecord.objects.get(key=key)
    except IdempotencyRecord.DoesNotExist:
        return None

    if record.request_hash != request_hash:
        raise IdempotencyConflictError(
            f"Idempotency-Key '{key}' was already used with a different account or amount."
        )

    return Response(json.loads(record.response_json), status=record.status_code)


def save_record(
    key: str,
    request_hash: str,
    response_data: dict,
    status_code: int,
) -> None:
    """Persist the idempotency record. MUST be called inside transaction.atomic()
    so this insert is atomic with the service call that produced response_data.

    TODO(postgres): on a multi-writer DB, two concurrent first-writes with the same
    key can both pass lookup_record and race to this INSERT. The UNIQUE constraint
    will cause the second to raise IntegrityError (unhandled 500). Fix: catch
    IntegrityError here, re-fetch the stored record, and return its response.
    Out of scope for this SQLite take-home.
    """
    IdempotencyRecord.objects.create(
        key=key,
        request_hash=request_hash,
        status_code=status_code,
        response_json=json.dumps(response_data, default=str),
    )
