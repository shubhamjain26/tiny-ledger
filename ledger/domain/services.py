"""Application services. The only place that constructs Transactions and Entries."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Iterable
from uuid import UUID

import uuid_utils

from ledger.domain.entities import Account, Entry, Side, Transaction
from ledger.domain.errors import AccountNotFoundError, InsufficientFundsError
from ledger.domain.money import parse_amount
from ledger.domain.repositories import AccountRepository, TransactionRepository


def _new_uuid() -> UUID:
    return UUID(str(uuid_utils.uuid7()))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _build_balanced_transaction(
    *, debit_account: UUID, credit_account: UUID, amount: Decimal, description: str
) -> Transaction:
    tx_id = _new_uuid()
    debit = Entry(
        id=_new_uuid(), transaction_id=tx_id, account_id=debit_account,
        side=Side.DEBIT, amount=amount,
    )
    credit = Entry(
        id=_new_uuid(), transaction_id=tx_id, account_id=credit_account,
        side=Side.CREDIT, amount=amount,
    )
    tx = Transaction(id=tx_id, description=description, created_at=_now(), entries=(debit, credit))
    tx.assert_balanced()
    return tx


def _require_account(accounts: AccountRepository, account_id: UUID) -> Account:
    account = accounts.get(account_id)
    if account is None:
        raise AccountNotFoundError(f"Account {account_id} not found.")
    return account


def post_deposit(
    *,
    accounts: AccountRepository,
    transactions: TransactionRepository,
    external_id: UUID,
    account_id: UUID,
    amount: Decimal | str,
    description: str,
) -> Transaction:
    """Record a deposit into `account_id`. Counterparty is the External account.

    Convention: deposit debits the user account, credits External.
    """
    parsed = parse_amount(amount)
    _require_account(accounts, account_id)
    _require_account(accounts, external_id)
    tx = _build_balanced_transaction(
        debit_account=account_id,
        credit_account=external_id,
        amount=parsed,
        description=description,
    )
    transactions.save(tx)
    return tx


def post_withdrawal(
    *,
    accounts: AccountRepository,
    transactions: TransactionRepository,
    external_id: UUID,
    account_id: UUID,
    amount: Decimal | str,
    description: str,
) -> Transaction:
    """Record a withdrawal from `account_id`. Counterparty is the External account.

    Convention: withdrawal debits External, credits the user account.
    Rejects with InsufficientFundsError if amount > current balance.
    """
    parsed = parse_amount(amount)
    _require_account(accounts, account_id)
    _require_account(accounts, external_id)
    balance = compute_balance(transactions, account_id)
    if parsed > balance:
        raise InsufficientFundsError(
            f"Withdrawal of {parsed} exceeds available balance ({balance})."
        )
    tx = _build_balanced_transaction(
        debit_account=external_id,
        credit_account=account_id,
        amount=parsed,
        description=description,
    )
    transactions.save(tx)
    return tx


def compute_balance(transactions: TransactionRepository, account_id: UUID) -> Decimal:
    """`sum(amount where side=DEBIT) - sum(amount where side=CREDIT)` for an account."""
    return transactions.balance_for_account(account_id)


def list_transactions(
    transactions: TransactionRepository,
    account_id: UUID,
    *,
    limit: int,
    before_id: UUID | None,
) -> list[Transaction]:
    return transactions.transactions_for_account(account_id, limit=limit, before_id=before_id)


def entries_for_account(transactions: TransactionRepository, account_id: UUID) -> Iterable[Entry]:
    return transactions.entries_for_account(account_id)
