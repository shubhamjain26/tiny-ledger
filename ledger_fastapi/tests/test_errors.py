from uuid import UUID

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID, NAME_MAX_LENGTH
from ledger_fastapi.errors import (
    AccountNotFoundError,
    DomainError,
    IdempotencyConflictError,
    InsufficientFundsError,
    InvalidAmountError,
    InvalidCursorError,
    InvalidIdempotencyKeyError,
    InvalidLimitError,
    InvalidNameError,
    MissingIdempotencyKeyError,
)


def test_domain_error_hierarchy():
    assert InvalidAmountError.code == "INVALID_AMOUNT"
    assert InvalidAmountError.http_status == 400
    assert AccountNotFoundError.code == "ACCOUNT_NOT_FOUND"
    assert AccountNotFoundError.http_status == 404
    assert InsufficientFundsError.code == "INSUFFICIENT_FUNDS"
    assert InsufficientFundsError.http_status == 409
    assert MissingIdempotencyKeyError.http_status == 400
    assert IdempotencyConflictError.http_status == 409


def test_constants():
    assert NAME_MAX_LENGTH == 100
    assert EXTERNAL_ACCOUNT_ID == UUID("0190000a-0000-7000-8000-000000000000")
