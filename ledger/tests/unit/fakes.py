"""In-memory repository implementations for unit tests.

These satisfy the Protocols in `ledger.domain.repositories` structurally.
They are intentionally simple; correctness over performance.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterator
from uuid import UUID

from ledger.domain.entities import Account, Entry, Side, Transaction


class InMemoryAccountRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Account] = {}

    def get(self, account_id: UUID) -> Account | None:
        return self._by_id.get(account_id)

    def save(self, account: Account) -> None:
        self._by_id[account.id] = account

    def list_excluding(
        self, exclude_ids: set[UUID], *, limit: int, before_id: UUID | None
    ) -> list[Account]:
        items = sorted(
            (a for a in self._by_id.values() if a.id not in exclude_ids),
            key=lambda a: a.id,
            reverse=True,
        )
        if before_id is not None:
            items = [a for a in items if a.id < before_id]
        return items[:limit]


class InMemoryTransactionRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Transaction] = {}

    def save(self, transaction: Transaction) -> None:
        self._by_id[transaction.id] = transaction

    def get(self, transaction_id: UUID) -> Transaction | None:
        return self._by_id.get(transaction_id)

    def entries_for_account(self, account_id: UUID) -> Iterator[Entry]:
        for tx in self._by_id.values():
            for entry in tx.entries:
                if entry.account_id == account_id:
                    yield entry

    def balance_for_account(self, account_id: UUID) -> Decimal:
        total = Decimal("0.00")
        for entry in self.entries_for_account(account_id):
            if entry.side is Side.DEBIT:
                total += entry.amount
            else:
                total -= entry.amount
        return total

    def transactions_for_account(
        self, account_id: UUID, *, limit: int, before_id: UUID | None
    ) -> list[Transaction]:
        items = sorted(
            (
                tx
                for tx in self._by_id.values()
                if any(e.account_id == account_id for e in tx.entries)
            ),
            key=lambda tx: tx.id,
            reverse=True,
        )
        if before_id is not None:
            items = [tx for tx in items if tx.id < before_id]
        return items[:limit]
