from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID

import uuid_utils
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ledger_fastapi import idempotency as idmp
from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID
from ledger_fastapi.errors import AccountNotFoundError, DomainError, InvalidNameError
from ledger_fastapi.money import parse_amount
from ledger_fastapi.pagination import decode_cursor, encode_cursor, parse_limit
from ledger_fastapi.schemas import (
    AccountResponse,
    BalanceResponse,
    CreateAccountRequest,
    MovementRequest,
    TransactionResponse,
)
from ledger_fastapi.services import (
    compute_balance,
    list_transactions,
    post_deposit,
    post_withdrawal,
)
from ledger_fastapi.store import AccountRecord, Store

logger = logging.getLogger(__name__)

# Single module-level store — one instance for the lifetime of the process.
# Tests reset it directly via conftest. No DI: nothing to inject or swap.
_store: Store = Store()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Exception handler ─────────────────────────────────────────────────────────

_TYPE_BASE = "https://tinyledger.example/errors/"


def _problem(*, status: int, code: str, title: str, detail: str, instance: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "type": _TYPE_BASE + code.lower().replace("_", "-"),
            "title": title,
            "status": status,
            "detail": detail,
            "instance": instance,
            "code": code,
        },
        media_type="application/problem+json",
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first["loc"][1:])
    return _problem(
        status=422,
        code="INVALID_REQUEST",
        title="Validation Error",
        detail=f"{field}: {first['msg']}" if field else first["msg"],
        instance=request.url.path,
    )


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    if exc.http_status >= 500:
        logger.error("domain error %s: %s", exc.code, exc)
    else:
        logger.warning("domain error %s: %s", exc.code, exc)
    return _problem(
        status=exc.http_status,
        code=exc.code,
        title=type(exc).__name__,
        detail=str(exc) or type(exc).__name__,
        instance=request.url.path,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _resolve_or_404(account_id: UUID) -> AccountRecord:
    if account_id == EXTERNAL_ACCOUNT_ID or account_id not in _store.accounts:
        raise AccountNotFoundError(f"Account {account_id} not found.")
    return _store.accounts[account_id]


def _account_response(record: AccountRecord) -> dict:
    balance = compute_balance(store=_store, account_id=record.id)
    return AccountResponse(
        id=record.id, name=record.name, balance=balance, created_at=record.created_at,
    ).model_dump(mode="json")


def _tx_response(tx, account_id: UUID) -> dict:
    user_entry = next(e for e in tx.entries if e.account_id == account_id)
    return TransactionResponse(
        id=tx.id,
        type="deposit" if user_entry.side == "DEBIT" else "withdrawal",
        amount=str(user_entry.amount),
        description=tx.description,
        created_at=tx.created_at,
    ).model_dump(mode="json")


# ── Account routes ────────────────────────────────────────────────────────────

@app.post("/api/v1/accounts", status_code=201)
def create_account(body: CreateAccountRequest):
    normalized = body.name.strip()
    if not normalized:
        raise InvalidNameError("Account name must not be empty after trimming.")
    account_id = UUID(str(uuid_utils.uuid7()))
    record = AccountRecord(id=account_id, name=normalized, created_at=datetime.now(timezone.utc))
    with _store.lock:
        _store.accounts[account_id] = record
    logger.info("account created id=%s name=%s", account_id, normalized)
    return _account_response(record)


@app.get("/api/v1/accounts")
def list_accounts(limit: str | None = None, cursor: str | None = None):
    lim = parse_limit(limit)
    before_id = decode_cursor(cursor) if cursor else None
    accounts = [
        a for a in sorted(_store.accounts.values(), key=lambda a: a.id, reverse=True)
        if a.id != EXTERNAL_ACCOUNT_ID
    ]
    if before_id is not None:
        accounts = [a for a in accounts if a.id < before_id]
    total = len(accounts)
    window = accounts[:lim + 1]
    page = window[:lim]
    next_cursor = encode_cursor(page[-1].id) if len(window) > lim else None
    return {"items": [_account_response(a) for a in page], "next_cursor": next_cursor, "total": total}


@app.get("/api/v1/accounts/{account_id}")
def get_account(account_id: UUID):
    record = _resolve_or_404(account_id)
    return _account_response(record)


# ── Movement routes ───────────────────────────────────────────────────────────

@app.post("/api/v1/accounts/{account_id}/deposits", status_code=201)
def deposit(account_id: UUID, body: MovementRequest, request: Request):
    key = idmp.validate_key(request.headers.get("Idempotency-Key"))
    amount = parse_amount(body.amount)
    request_hash = idmp.build_request_hash(account_id, str(amount))
    cached = idmp.lookup_record(store=_store, key=key, request_hash=request_hash)
    if cached is not None:
        return JSONResponse(content=cached, status_code=201)
    _resolve_or_404(account_id)
    with _store.lock:
        tx = post_deposit(store=_store, account_id=account_id, amount=amount, description=body.description)
        response_data = _tx_response(tx, account_id)
        idmp.save_record(store=_store, key=key, request_hash=request_hash,
                         response_data=response_data, status_code=201)
    logger.info("deposit account_id=%s amount=%s tx_id=%s", account_id, amount, tx.id)
    return response_data


@app.post("/api/v1/accounts/{account_id}/withdrawals", status_code=201)
def withdrawal(account_id: UUID, body: MovementRequest, request: Request):
    key = idmp.validate_key(request.headers.get("Idempotency-Key"))
    amount = parse_amount(body.amount)
    request_hash = idmp.build_request_hash(account_id, str(amount))
    cached = idmp.lookup_record(store=_store, key=key, request_hash=request_hash)
    if cached is not None:
        return JSONResponse(content=cached, status_code=201)
    _resolve_or_404(account_id)
    with _store.lock:
        tx = post_withdrawal(store=_store, account_id=account_id, amount=amount, description=body.description)
        response_data = _tx_response(tx, account_id)
        idmp.save_record(store=_store, key=key, request_hash=request_hash,
                         response_data=response_data, status_code=201)
    logger.info("withdrawal account_id=%s amount=%s tx_id=%s", account_id, amount, tx.id)
    return response_data


# ── Balance + history routes ──────────────────────────────────────────────────

@app.get("/api/v1/accounts/{account_id}/balance")
def get_balance(account_id: UUID):
    record = _resolve_or_404(account_id)
    balance = compute_balance(store=_store, account_id=record.id)
    return BalanceResponse(
        account_id=record.id, balance=balance, as_of=datetime.now(timezone.utc),
    ).model_dump(mode="json")


@app.get("/api/v1/accounts/{account_id}/transactions")
def get_transactions(account_id: UUID, limit: str | None = None, cursor: str | None = None):
    _resolve_or_404(account_id)
    lim = parse_limit(limit)
    before_id = decode_cursor(cursor) if cursor else None
    all_txs = list_transactions(store=_store, account_id=account_id, limit=None, before_id=None)
    total = len(all_txs)
    txs = list_transactions(store=_store, account_id=account_id, limit=lim + 1, before_id=before_id)
    page = txs[:lim]
    next_cursor = encode_cursor(page[-1].id) if len(txs) > lim else None
    return {"items": [_tx_response(tx, account_id) for tx in page], "next_cursor": next_cursor, "total": total}
