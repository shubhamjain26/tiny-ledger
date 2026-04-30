from uuid import UUID

import pytest
import uuid_utils

from ledger_fastapi.errors import (
    IdempotencyConflictError,
    InvalidIdempotencyKeyError,
    MissingIdempotencyKeyError,
)
from ledger_fastapi.idempotency import (
    build_request_hash,
    lookup_record,
    save_record,
    validate_key,
)
from ledger_fastapi.store import Store


@pytest.fixture
def store():
    return Store()


def test_validate_key_none_raises():
    with pytest.raises(MissingIdempotencyKeyError):
        validate_key(None)


def test_validate_key_empty_raises():
    with pytest.raises(InvalidIdempotencyKeyError):
        validate_key("")


def test_validate_key_over_255_raises():
    with pytest.raises(InvalidIdempotencyKeyError):
        validate_key("x" * 256)


def test_validate_key_255_chars_ok():
    key = "x" * 255
    assert validate_key(key) == key


def test_validate_key_returns_key():
    assert validate_key("my-key-123") == "my-key-123"


def test_lookup_unknown_key_returns_none(store):
    h = build_request_hash(UUID(str(uuid_utils.uuid7())), "50.00")
    assert lookup_record(store=store, key="nonexistent", request_hash=h) is None


def test_save_then_lookup(store):
    account_id = UUID(str(uuid_utils.uuid7()))
    key = "key-1"
    h = build_request_hash(account_id, "100.00")
    response = {"id": str(account_id), "amount": "100.00"}
    save_record(store=store, key=key, request_hash=h, response_data=response, status_code=201)
    result = lookup_record(store=store, key=key, request_hash=h)
    assert result == response


def test_conflict_on_different_hash(store):
    account_id = UUID(str(uuid_utils.uuid7()))
    key = "key-conflict"
    h1 = build_request_hash(account_id, "50.00")
    h2 = build_request_hash(account_id, "99.00")
    save_record(store=store, key=key, request_hash=h1, response_data={}, status_code=201)
    with pytest.raises(IdempotencyConflictError):
        lookup_record(store=store, key=key, request_hash=h2)


def test_different_accounts_produce_different_hashes():
    id1 = UUID(str(uuid_utils.uuid7()))
    id2 = UUID(str(uuid_utils.uuid7()))
    assert build_request_hash(id1, "50.00") != build_request_hash(id2, "50.00")


def test_same_inputs_produce_same_hash():
    account_id = UUID(str(uuid_utils.uuid7()))
    h1 = build_request_hash(account_id, "50.00")
    h2 = build_request_hash(account_id, "50.00")
    assert h1 == h2
