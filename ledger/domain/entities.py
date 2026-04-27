"""Domain entities — pure dataclasses with explicit invariants.

These are deliberately separate from the ORM models in `ledger/infrastructure/`.
The repository layer translates between the two. Domain code never imports Django.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Self
from uuid import UUID

import uuid_utils

from ledger.domain.errors import InvalidNameError, UnbalancedTransactionError

NAME_MAX_LENGTH = 100


class Side(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


@dataclass(frozen=True, slots=True)
class Account:
    id: UUID
    name: str
    created_at: datetime

    @classmethod
    def new(cls, *, id: UUID | None = None, name: str, created_at: datetime | None = None) -> Self:
        normalized = name.strip()
        if not normalized:
            raise InvalidNameError("Account name must not be empty after trimming.")
        if len(normalized) > NAME_MAX_LENGTH:
            raise InvalidNameError(f"Account name must be at most {NAME_MAX_LENGTH} characters.")
        return cls(
            id=id or UUID(str(uuid_utils.uuid7())),
            name=normalized,
            created_at=created_at or datetime.now(timezone.utc),
        )


@dataclass(frozen=True, slots=True)
class Entry:
    id: UUID
    transaction_id: UUID
    account_id: UUID
    side: Side
    amount: Decimal


@dataclass(frozen=True, slots=True)
class Transaction:
    id: UUID
    description: str
    created_at: datetime
    entries: tuple[Entry, ...] = field(default_factory=tuple)

    def assert_balanced(self) -> None:
        """Enforce the double-entry invariant: exactly two entries, one DEBIT and one
        CREDIT, with equal amounts. Raises UnbalancedTransactionError otherwise.
        """
        if len(self.entries) != 2:
            raise UnbalancedTransactionError(
                f"Transaction must have exactly 2 entries, got {len(self.entries)}."
            )
        debits = [e for e in self.entries if e.side is Side.DEBIT]
        credits = [e for e in self.entries if e.side is Side.CREDIT]
        if len(debits) != 1 or len(credits) != 1:
            raise UnbalancedTransactionError("Transaction must have exactly one DEBIT and one CREDIT.")
        if debits[0].amount != credits[0].amount:
            raise UnbalancedTransactionError(
                f"Debit ({debits[0].amount}) and credit ({credits[0].amount}) amounts must match."
            )
