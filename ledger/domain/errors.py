"""Domain exception hierarchy.

Every domain error has a stable string `code` and an `http_status`. The API
exception handler translates these to RFC 7807 responses; no HTTP knowledge
leaks into the domain layer.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all domain errors."""

    code: str = "INTERNAL_ERROR"
    http_status: int = 500


class InvalidAmountError(DomainError):
    code = "INVALID_AMOUNT"
    http_status = 400


class InvalidNameError(DomainError):
    code = "INVALID_NAME"
    http_status = 400


class InvalidCursorError(DomainError):
    code = "INVALID_CURSOR"
    http_status = 400


class InvalidLimitError(DomainError):
    code = "INVALID_LIMIT"
    http_status = 400


class AccountNotFoundError(DomainError):
    code = "ACCOUNT_NOT_FOUND"
    http_status = 404


class InsufficientFundsError(DomainError):
    code = "INSUFFICIENT_FUNDS"
    http_status = 409


class UnbalancedTransactionError(DomainError):
    code = "UNBALANCED_TRANSACTION"
    http_status = 500  # caller can never trigger this directly; service-layer bug


class TransactionImmutableError(DomainError):
    code = "TRANSACTION_IMMUTABLE"
    http_status = 500


class EntryImmutableError(DomainError):
    code = "ENTRY_IMMUTABLE"
    http_status = 500


class AccountImmutableError(DomainError):
    code = "ACCOUNT_IMMUTABLE"
    http_status = 500


class MissingIdempotencyKeyError(DomainError):
    code = "MISSING_IDEMPOTENCY_KEY"
    http_status = 400


class InvalidIdempotencyKeyError(DomainError):
    code = "INVALID_IDEMPOTENCY_KEY"
    http_status = 400


class IdempotencyConflictError(DomainError):
    code = "IDEMPOTENCY_CONFLICT"
    http_status = 409


class IdempotencyRecordImmutableError(DomainError):
    code = "IDEMPOTENCY_RECORD_IMMUTABLE"
    http_status = 500
