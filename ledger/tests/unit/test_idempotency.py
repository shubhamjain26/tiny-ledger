from uuid import UUID

import pytest

from ledger.api.idempotency import build_request_hash, validate_key
from ledger.domain.errors import (
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
    MissingIdempotencyKeyError,
)


def test_missing_idempotency_key_error_has_correct_code():
    err = MissingIdempotencyKeyError("header required")
    assert err.code == "MISSING_IDEMPOTENCY_KEY"
    assert err.http_status == 400


def test_invalid_idempotency_key_error_has_correct_code():
    err = InvalidIdempotencyKeyError("too long")
    assert err.code == "INVALID_IDEMPOTENCY_KEY"
    assert err.http_status == 400


def test_idempotency_conflict_error_has_correct_code():
    err = IdempotencyConflictError("key reused")
    assert err.code == "IDEMPOTENCY_CONFLICT"
    assert err.http_status == 409


def test_validate_key_raises_missing_when_header_absent():
    with pytest.raises(MissingIdempotencyKeyError):
        validate_key(None)


def test_validate_key_raises_invalid_when_empty_string():
    with pytest.raises(InvalidIdempotencyKeyError):
        validate_key("")


def test_validate_key_raises_invalid_when_too_long():
    with pytest.raises(InvalidIdempotencyKeyError):
        validate_key("x" * 256)


def test_validate_key_accepts_single_char():
    assert validate_key("x") == "x"


def test_validate_key_returns_key_when_valid():
    assert validate_key("abc-123") == "abc-123"


def test_validate_key_accepts_255_chars():
    key = "k" * 255
    assert validate_key(key) == key


def test_build_request_hash_is_deterministic():
    account_id = UUID("01900000-0000-7000-8000-000000000001")
    h1 = build_request_hash(account_id, "50.00")
    h2 = build_request_hash(account_id, "50.00")
    assert h1 == h2


def test_build_request_hash_differs_for_different_amounts():
    account_id = UUID("01900000-0000-7000-8000-000000000001")
    assert build_request_hash(account_id, "50.00") != build_request_hash(account_id, "100.00")


def test_build_request_hash_differs_for_different_accounts():
    h1 = build_request_hash(UUID("01900000-0000-7000-8000-000000000001"), "50.00")
    h2 = build_request_hash(UUID("01900000-0000-7000-8000-000000000002"), "50.00")
    assert h1 != h2


def test_build_request_hash_is_64_hex_chars():
    h = build_request_hash(UUID("01900000-0000-7000-8000-000000000001"), "50.00")
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)
