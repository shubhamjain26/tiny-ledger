from decimal import Decimal
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from ledger_fastapi.constants import NAME_MAX_LENGTH
from ledger_fastapi.schemas import AccountResponse, CreateAccountRequest, MovementRequest


def test_create_account_max_length_matches_domain_constant():
    field_info = CreateAccountRequest.model_fields["name"]
    assert field_info.metadata[0].max_length == NAME_MAX_LENGTH


def test_account_response_serializes_balance_as_string():
    r = AccountResponse(id=uuid4(), name="Alice", balance=Decimal("10.50"), created_at=datetime.now(timezone.utc))
    data = r.model_dump(mode="json")
    assert data["balance"] == "10.50"


def test_movement_request_accepts_string_amount():
    req = MovementRequest(amount="50.00")
    assert req.amount == "50.00"
