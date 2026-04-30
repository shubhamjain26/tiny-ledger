from __future__ import annotations

import hashlib
from uuid import UUID

from ledger_fastapi.errors import (
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
    MissingIdempotencyKeyError,
)
from ledger_fastapi.store import IdempotencyRecord, Store


def validate_key(key: str | None) -> str:
    if key is None:
        raise MissingIdempotencyKeyError("Idempotency-Key header is required.")
    if len(key) == 0 or len(key) > 255:
        raise InvalidIdempotencyKeyError("Idempotency-Key must be 1-255 characters.")
    return key


def build_request_hash(account_id: UUID, amount: str) -> str:
    return hashlib.sha256(f"{account_id}:{amount}".encode()).hexdigest()


def lookup_record(*, store: Store, key: str, request_hash: str) -> dict | None:
    record = store.idempotency.get(key)
    if record is None:
        return None
    if record.request_hash != request_hash:
        raise IdempotencyConflictError(f"Idempotency-Key '{key}' used with different payload.")
    return record.response_data


def save_record(
    *, store: Store, key: str, request_hash: str, response_data: dict, status_code: int,
) -> None:
    store.idempotency[key] = IdempotencyRecord(
        key=key,
        request_hash=request_hash,
        status_code=status_code,
        response_data=response_data,
    )
