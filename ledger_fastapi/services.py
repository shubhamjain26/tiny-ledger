from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import uuid_utils

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID
from ledger_fastapi.errors import AccountNotFoundError, InsufficientFundsError
from ledger_fastapi.store import EntryRecord, Store, TransactionRecord


def _new_uuid() -> UUID:
    return UUID(str(uuid_utils.uuid7()))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require_account(store: Store, account_id: UUID) -> None:
    if account_id not in store.accounts:
        raise AccountNotFoundError(f"Account {account_id} not found.")


def compute_balance(*, store: Store, account_id: UUID) -> Decimal:
    # O(N) over all transactions — acceptable for in-memory demo; no SQL aggregate available.
    total = Decimal("0.00")
    for tx in store.transactions.values():
        for e in tx.entries:
            if e.account_id == account_id:
                total += e.amount if e.side == "DEBIT" else -e.amount
    return total


def _build_transaction(
    *,
    store: Store,
    debit_account: UUID,
    credit_account: UUID,
    amount: Decimal,
    description: str,
) -> TransactionRecord:
    tx_id = _new_uuid()
    debit = EntryRecord(
        id=_new_uuid(), transaction_id=tx_id,
        account_id=debit_account, side="DEBIT", amount=amount,
    )
    credit = EntryRecord(
        id=_new_uuid(), transaction_id=tx_id,
        account_id=credit_account, side="CREDIT", amount=amount,
    )
    tx = TransactionRecord(
        id=tx_id, description=description, created_at=_now(), entries=[debit, credit],
    )
    store.transactions[tx_id] = tx
    return tx


def post_deposit(
    *, store: Store, account_id: UUID, amount: Decimal, description: str,
) -> TransactionRecord:
    _require_account(store, account_id)
    _require_account(store, EXTERNAL_ACCOUNT_ID)
    return _build_transaction(
        store=store,
        debit_account=account_id,
        credit_account=EXTERNAL_ACCOUNT_ID,
        amount=amount,
        description=description,
    )


def post_withdrawal(
    *, store: Store, account_id: UUID, amount: Decimal, description: str,
) -> TransactionRecord:
    _require_account(store, account_id)
    _require_account(store, EXTERNAL_ACCOUNT_ID)
    balance = compute_balance(store=store, account_id=account_id)
    if amount > balance:
        raise InsufficientFundsError(f"Withdrawal of {amount} exceeds balance ({balance}).")
    return _build_transaction(
        store=store,
        debit_account=EXTERNAL_ACCOUNT_ID,
        credit_account=account_id,
        amount=amount,
        description=description,
    )


def list_transactions(
    *, store: Store, account_id: UUID, limit: int | None, before_id: UUID | None,
) -> list[TransactionRecord]:
    relevant = [
        tx for tx in store.transactions.values()
        if any(e.account_id == account_id for e in tx.entries)
    ]
    relevant.sort(key=lambda tx: tx.id, reverse=True)
    if before_id is not None:
        relevant = [tx for tx in relevant if tx.id < before_id]
    return relevant if limit is None else relevant[:limit]
