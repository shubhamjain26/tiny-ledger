"""Repository Protocols — the only contract between domain services and persistence.

We use `typing.Protocol` (PEP 544) instead of `abc.ABC` so that test fakes can
satisfy the contract structurally, without inheriting from a Django-aware base
class.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterator, Protocol
from uuid import UUID

from ledger.domain.entities import Account, Entry, Transaction


class AccountRepository(Protocol):
    def get(self, account_id: UUID) -> Account | None: ...
    def save(self, account: Account) -> None: ...
    def list_excluding(self, exclude_ids: set[UUID], *, limit: int, before_id: UUID | None) -> list[Account]: ...


class TransactionRepository(Protocol):
    def save(self, transaction: Transaction) -> None: ...
    def entries_for_account(self, account_id: UUID) -> Iterator[Entry]: ...
    def balance_for_account(self, account_id: UUID) -> Decimal: ...
    def transactions_for_account(
        self, account_id: UUID, *, limit: int, before_id: UUID | None
    ) -> list[Transaction]: ...
    def get(self, transaction_id: UUID) -> Transaction | None: ...
