from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer

from ledger_fastapi.constants import NAME_MAX_LENGTH


class CreateAccountRequest(BaseModel):
    name: str = Field(max_length=NAME_MAX_LENGTH)


class AccountResponse(BaseModel):
    id: UUID
    name: str
    balance: Decimal
    created_at: datetime

    @field_serializer("balance")
    def serialize_balance(self, v: Decimal) -> str:
        return str(v)


class MovementRequest(BaseModel):
    amount: str
    description: str = ""


class TransactionEntryResponse(BaseModel):
    id: UUID
    account_id: UUID
    side: str
    amount: str


class TransactionResponse(BaseModel):
    id: UUID
    description: str
    created_at: datetime
    entries: list[TransactionEntryResponse]


class BalanceResponse(BaseModel):
    account_id: UUID
    balance: Decimal
    as_of: datetime

    @field_serializer("balance")
    def serialize_balance(self, v: Decimal) -> str:
        return str(v)
