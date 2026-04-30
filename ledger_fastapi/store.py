from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID


@dataclass
class AccountRecord:
    id: UUID
    name: str
    created_at: datetime


@dataclass
class EntryRecord:
    id: UUID
    transaction_id: UUID
    account_id: UUID
    side: str  # "DEBIT" | "CREDIT" — only stored field, never duplicated
    amount: Decimal


@dataclass
class TransactionRecord:
    id: UUID
    description: str
    created_at: datetime
    entries: list[EntryRecord] = field(default_factory=list)
    # No movement_type or movement_amount — derived from entries at read time.
    # type   = "deposit"    if user entry side == DEBIT  else "withdrawal"
    # amount = user entry amount (single source of truth)


@dataclass
class IdempotencyRecord:
    key: str
    request_hash: str
    status_code: int
    response_data: dict


class Store:
    def __init__(self, external_id: UUID = EXTERNAL_ACCOUNT_ID) -> None:
        self._external_id = external_id
        self._lock = threading.Lock()
        self.accounts: dict[UUID, AccountRecord] = {}
        self.transactions: dict[UUID, TransactionRecord] = {}
        self.idempotency: dict[str, IdempotencyRecord] = {}
        self._seed()

    def _seed(self) -> None:
        self.accounts[self._external_id] = AccountRecord(
            id=self._external_id,
            name="External",
            created_at=datetime.now(timezone.utc),
        )

    def reset(self) -> None:
        with self._lock:
            self.accounts.clear()
            self.transactions.clear()
            self.idempotency.clear()
            self._seed()

    @property
    def lock(self) -> threading.Lock:
        return self._lock
