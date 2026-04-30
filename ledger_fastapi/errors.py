from __future__ import annotations


class DomainError(Exception):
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


class MissingIdempotencyKeyError(DomainError):
    code = "MISSING_IDEMPOTENCY_KEY"
    http_status = 400


class InvalidIdempotencyKeyError(DomainError):
    code = "INVALID_IDEMPOTENCY_KEY"
    http_status = 400


class IdempotencyConflictError(DomainError):
    code = "IDEMPOTENCY_CONFLICT"
    http_status = 409
